"""
QlikSense License Manager
Implements logic to identify inactive users and manage deallocations
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from qrs_client import QRSClient

logger = logging.getLogger(__name__)


@dataclass
class UserLicenseInfo:
    """User license information"""
    allocation_id: str
    user_id: str
    user_name: str
    user_domain: str
    license_type: str
    allocated_date: datetime
    last_access_date: Optional[datetime]
    is_active: bool
    days_inactive: int


@dataclass
class LicenseCleanupResult:
    """License cleanup operation result"""
    total_licenses_checked: int
    inactive_users_found: int
    licenses_deallocated: int
    errors: List[str]
    deallocated_users: List[UserLicenseInfo]


class LicenseManager:
    """Main manager for license cleanup operations"""
    
    def __init__(self, qrs_client: QRSClient, config: Dict):
        """
        Initialize license manager
        
        Args:
            qrs_client: Configured QRS client
            config: System configuration
        """
        self.qrs_client = qrs_client
        self.config = config
        self.inactive_days = config['license_cleanup']['inactive_days']
        self.license_types = config['license_cleanup']['license_types']
        self.excluded_users = config['license_cleanup']['excluded_users']
        self.excluded_domains = config['license_cleanup']['excluded_domains']
        self.dry_run = config['license_cleanup']['dry_run']
        
        logger.info(f"LicenseManager initialized - Inactive days: {self.inactive_days}, Dry-run: {self.dry_run}")
    
    def _is_user_excluded(self, user_name: str, user_domain: str) -> bool:
        """
        Check if user should be excluded from cleanup
        
        Args:
            user_name: User name
            user_domain: User domain
            
        Returns:
            True if user should be excluded
        """
        # Check excluded users
        if user_name.lower() in [u.lower() for u in self.excluded_users]:
            return True
        
        # Check excluded domains
        if user_domain.upper() in [d.upper() for d in self.excluded_domains]:
            return True
        
        return False
    
    def _parse_date(self, date_str: str) -> Optional[datetime]:
        """
        Convert date string to datetime
        
        Args:
            date_str: Date string in ISO format
            
        Returns:
            Datetime object or None if invalid
        """
        if not date_str:
            return None
        
        try:
            # Remove timezone info if present and convert
            if 'T' in date_str:
                date_str = date_str.split('T')[0] + ' ' + date_str.split('T')[1].split('.')[0]
            return datetime.fromisoformat(date_str.replace('Z', ''))
        except (ValueError, AttributeError) as e:
            logger.warning(f"Error converting date '{date_str}': {str(e)}")
            return None
    
    def _get_user_last_access(self, user_id: str) -> Optional[datetime]:
        """
        Get user's last access date
        
        Args:
            user_id: User ID
            
        Returns:
            Last access date or None
        """
        try:
            # Get user sessions
            sessions = self.qrs_client.get_user_sessions(user_id)
            
            if not sessions:
                logger.debug(f"No sessions found for user {user_id}")
                return None
            
            # Find most recent session
            latest_access = None
            for session in sessions:
                if 'createdDate' in session:
                    access_date = self._parse_date(session['createdDate'])
                    if access_date and (not latest_access or access_date > latest_access):
                        latest_access = access_date
            
            return latest_access
            
        except Exception as e:
            logger.error(f"Error getting last access for user {user_id}: {str(e)}")
            return None
    
    def _calculate_inactive_days(self, last_access: Optional[datetime], 
                                allocated_date: datetime) -> int:
        """
        Calculate days of inactivity
        
        Args:
            last_access: Last access date
            allocated_date: License allocation date
            
        Returns:
            Number of inactive days
        """
        now = datetime.now()
        
        if last_access:
            # Use last access as reference
            return (now - last_access).days
        else:
            # If never accessed, use allocation date
            return (now - allocated_date).days
    
    def get_analyzer_license_info(self) -> List[UserLicenseInfo]:
        """
        Get Analyzer license information
        
        Returns:
            List with Analyzer license information
        """
        logger.info("Getting Analyzer license information...")
        
        try:
            allocations = self.qrs_client.get_analyzer_access_allocations()
            logger.info(f"Total Analyzer licenses found: {len(allocations)}")
            license_info = []
            
            for allocation in allocations:
                try:
                    user_data = allocation.get('user', {})
                    user_id = user_data.get('id', '')
                    user_name = user_data.get('name', 'Unknown')
                    user_domain = user_data.get('userDirectory', 'Unknown')
                    
                    # Check if user should be excluded
                    if self._is_user_excluded(user_name, user_domain):
                        logger.debug(f"User {user_name}@{user_domain} excluded from cleanup")
                        continue
                    
                    allocated_date = self._parse_date(allocation.get('createdDate', ''))
                    if not allocated_date:
                        allocated_date = datetime.now() - timedelta(days=365)  # Fallback
                    
                    # Get last access from allocation's lastUsed field
                    last_access = self._parse_date(allocation.get('lastUsed', ''))
                    
                    # Calculate inactive days
                    days_inactive = self._calculate_inactive_days(last_access, allocated_date)
                    is_active = days_inactive < self.inactive_days
                    
                    license_info.append(UserLicenseInfo(
                        allocation_id=allocation.get('id', ''),
                        user_id=user_id,
                        user_name=user_name,
                        user_domain=user_domain,
                        license_type='analyzer',
                        allocated_date=allocated_date,
                        last_access_date=last_access,
                        is_active=is_active,
                        days_inactive=days_inactive
                    ))
                    
                except Exception as e:
                    logger.error(f"Error processing allocation: {str(e)}")
                    continue
            
            logger.info(f"Processed {len(license_info)} Analyzer licenses")
            return license_info
            
        except Exception as e:
            logger.error(f"Error getting Analyzer license information: {str(e)}")
            raise
    
    def get_user_license_info(self) -> List[UserLicenseInfo]:
        """
        Get user license information (Professional)
        
        Returns:
            List with user license information
        """
        logger.info("Getting user license information...")
        
        try:
            allocations = self.qrs_client.get_user_access_allocations()
            license_info = []
            
            for allocation in allocations:
                try:
                    user_data = allocation.get('user', {})
                    user_id = user_data.get('id', '')
                    user_name = user_data.get('name', 'Unknown')
                    user_domain = user_data.get('userDirectory', 'Unknown')
                    
                    # Check if user should be excluded
                    if self._is_user_excluded(user_name, user_domain):
                        logger.debug(f"User {user_name}@{user_domain} excluded from cleanup")
                        continue
                    
                    allocated_date = self._parse_date(allocation.get('createdDate', ''))
                    if not allocated_date:
                        allocated_date = datetime.now() - timedelta(days=365)  # Fallback
                    
                    # Get last access
                    last_access = self._get_user_last_access(user_id)
                    
                    # Calculate inactive days
                    days_inactive = self._calculate_inactive_days(last_access, allocated_date)
                    is_active = days_inactive < self.inactive_days
                    
                    license_info.append(UserLicenseInfo(
                        allocation_id=allocation.get('id', ''),
                        user_id=user_id,
                        user_name=user_name,
                        user_domain=user_domain,
                        license_type='professional',
                        allocated_date=allocated_date,
                        last_access_date=last_access,
                        is_active=is_active,
                        days_inactive=days_inactive
                    ))
                    
                except Exception as e:
                    logger.error(f"Error processing allocation: {str(e)}")
                    continue
            
            logger.info(f"Processed {len(license_info)} user licenses")
            return license_info
            
        except Exception as e:
            logger.error(f"Error getting user license information: {str(e)}")
            raise
    
    def identify_inactive_users(self) -> List[UserLicenseInfo]:
        """
        Identify inactive users based on configuration
        
        Returns:
            List of inactive users
        """
        logger.info("Identifying inactive users...")
        
        inactive_users = []
        
        # Process configured license types
        for license_type in self.license_types:
            if license_type.lower() == 'analyzer':
                license_info = self.get_analyzer_license_info()
            elif license_type.lower() == 'professional':
                license_info = self.get_user_license_info()
            else:
                logger.warning(f"Unsupported license type: {license_type}")
                continue
            
            # Filter inactive users
            for user_info in license_info:
                if not user_info.is_active:
                    inactive_users.append(user_info)
                    logger.info(f"Inactive user found: {user_info.user_name}@{user_info.user_domain} "
                              f"({user_info.days_inactive} days)")
        
        logger.info(f"Total inactive users found: {len(inactive_users)}")
        return inactive_users
    
    def deallocate_licenses(self, inactive_users: List[UserLicenseInfo]) -> LicenseCleanupResult:
        """
        Deallocate licenses from inactive users
        
        Args:
            inactive_users: List of inactive users
            
        Returns:
            Cleanup operation result
        """
        logger.info(f"Starting deallocation of {len(inactive_users)} licenses...")
        
        result = LicenseCleanupResult(
            total_licenses_checked=len(inactive_users),
            inactive_users_found=len(inactive_users),
            licenses_deallocated=0,
            errors=[],
            deallocated_users=[]
        )
        
        if self.dry_run:
            logger.info("DRY-RUN MODE: Simulating deallocations...")
            result.licenses_deallocated = len(inactive_users)
            result.deallocated_users = inactive_users
            return result
        
        # Execute deallocations
        for user_info in inactive_users:
            try:
                success = False
                
                if user_info.license_type == 'analyzer':
                    success = self.qrs_client.deallocate_analyzer_license(user_info.allocation_id)
                elif user_info.license_type == 'professional':
                    success = self.qrs_client.deallocate_user_license(user_info.allocation_id)
                
                if success:
                    result.licenses_deallocated += 1
                    result.deallocated_users.append(user_info)
                    logger.info(f"License deallocated: {user_info.user_name}@{user_info.user_domain}")
                else:
                    error_msg = f"Failed to deallocate license: {user_info.user_name}@{user_info.user_domain}"
                    result.errors.append(error_msg)
                    logger.error(error_msg)
                    
            except Exception as e:
                error_msg = f"Error deallocating license for {user_info.user_name}@{user_info.user_domain}: {str(e)}"
                result.errors.append(error_msg)
                logger.error(error_msg)
        
        logger.info(f"Deallocation completed: {result.licenses_deallocated} licenses removed, "
                   f"{len(result.errors)} errors")
        
        return result
    
    def run_cleanup(self) -> LicenseCleanupResult:
        """
        Execute complete license cleanup process
        
        Returns:
            Cleanup operation result
        """
        logger.info("Starting license cleanup process...")
        
        try:
            # Test connection
            if not self.qrs_client.test_connection():
                raise Exception("Failed to connect to QRS API")
            
            # Identify inactive users
            inactive_users = self.identify_inactive_users()
            
            if not inactive_users:
                logger.info("No inactive users found")
                return LicenseCleanupResult(
                    total_licenses_checked=0,
                    inactive_users_found=0,
                    licenses_deallocated=0,
                    errors=[],
                    deallocated_users=[]
                )
            
            # Deallocate licenses
            result = self.deallocate_licenses(inactive_users)
            
            logger.info("License cleanup process completed successfully")
            return result
            
        except Exception as e:
            logger.error(f"Error during cleanup process: {str(e)}")
            raise