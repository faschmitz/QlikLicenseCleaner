"""
QRS API Client for QlikSense On-Premise
Implements authentication and methods to interact with the API
"""

import requests
import json
import uuid
import ssl
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
import urllib3

# Disable SSL warnings for self-signed certificates
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

logger = logging.getLogger(__name__)


class QRSClient:
    """Client for interacting with QlikSense QRS API"""
    
    def __init__(self, server_url: str, port: int = 4242, 
                 client_cert: str = None, client_key: str = None, 
                 ca_cert: str = None, verify_ssl: bool = False,
                 user: str = None):
        """
        Initialize QRS client
        
        Args:
            server_url: QlikSense server URL
            port: QRS API port (default 4242)
            client_cert: Path to client certificate
            client_key: Path to private key
            ca_cert: Path to CA certificate
            verify_ssl: Verify SSL certificates
            user: User for X-Qlik-User header
        """
        self.server_url = server_url.rstrip('/')
        self.port = port
        self.base_url = f"{self.server_url}:{self.port}/qrs"
        self.verify_ssl = verify_ssl
        self.user = user
        
        # Configure certificates
        self.cert = None
        if client_cert and client_key:
            self.cert = (client_cert, client_key)
        
        self.ca_cert = ca_cert if verify_ssl else False
        
        # Configure HTTP session
        self.session = requests.Session()
        if self.cert:
            self.session.cert = self.cert
        self.session.verify = self.ca_cert
        
        logger.info(f"QRS Client initialized for {self.base_url}")
    
    def _generate_xrfkey(self) -> str:
        """Generate XRF key required for QRS API"""
        return str(uuid.uuid4()).replace('-', '')[:16]
    
    def _get_headers(self, xrfkey: str) -> Dict[str, str]:
        """Return default headers for QRS requests"""
        headers = {
            'X-Qlik-Xrfkey': xrfkey,
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }
        
        # Add X-Qlik-User header if user is specified
        if self.user:
            headers['X-Qlik-User'] = f'UserDirectory={self.user.split("\\")[0]};UserId={self.user.split("\\")[1]}'
        
        return headers
    
    def _make_request(self, method: str, endpoint: str, 
                      params: Dict = None, data: Dict = None,
                      timeout: int = 30) -> requests.Response:
        """
        Make request to QRS API
        
        Args:
            method: HTTP method (GET, POST, PUT, DELETE)
            endpoint: API endpoint (without /qrs)
            params: Query string parameters
            data: Data for POST/PUT
            timeout: Request timeout
            
        Returns:
            Response object
        """
        xrfkey = self._generate_xrfkey()
        headers = self._get_headers(xrfkey)
        
        # Add xrfkey to parameters
        if params is None:
            params = {}
        params['xrfkey'] = xrfkey
        
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        
        logger.debug(f"Making {method} request to {url}")
        
        try:
            response = self.session.request(
                method=method,
                url=url,
                headers=headers,
                params=params,
                json=data,
                timeout=timeout
            )
            
            logger.debug(f"Response: {response.status_code}")
            logger.debug(f"Response content type: {response.headers.get('content-type', 'unknown')}")
            logger.debug(f"Response text preview: {response.text[:200]}...")
            
            if response.status_code not in [200, 201, 204]:
                logger.error(f"Request error: {response.status_code} - {response.text}")
                response.raise_for_status()
            
            return response
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Request error to {url}: {str(e)}")
            raise
    
    def test_connection(self) -> bool:
        """
        Test connection to QRS API
        
        Returns:
            True if connection successful
        """
        try:
            response = self._make_request('GET', '/about')
            logger.info("QRS API connection established successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to QRS API: {str(e)}")
            return False
    
    def get_license_access_types(self) -> List[Dict]:
        """
        Get license access type information
        
        Returns:
            List with license type information
        """
        try:
            response = self._make_request('GET', '/license/accesstypeinfo')
            return response.json()
        except Exception as e:
            logger.error(f"Error getting access types: {str(e)}")
            raise
    
    def get_analyzer_access_allocations(self) -> List[Dict]:
        """
        Get Analyzer access allocations
        
        Returns:
            List with Analyzer license allocations
        """
        try:
            response = self._make_request('GET', '/license/analyzeraccesstype/full')
            return response.json()
        except Exception as e:
            logger.error(f"Error getting Analyzer allocations: {str(e)}")
            raise
    
    def get_user_access_allocations(self) -> List[Dict]:
        """
        Get user access allocations
        
        Returns:
            List with user license allocations
        """
        try:
            response = self._make_request('GET', '/license/useraccesstype/full')
            return response.json()
        except Exception as e:
            logger.error(f"Error getting user allocations: {str(e)}")
            raise
    
    def get_user_sessions(self, user_id: str = None) -> List[Dict]:
        """
        Get user sessions to check activity
        
        Args:
            user_id: Specific user ID (optional)
            
        Returns:
            List with user sessions
        """
        try:
            endpoint = '/usersession/full'
            params = {}
            if user_id:
                params['filter'] = f"userId eq '{user_id}'"
            
            response = self._make_request('GET', endpoint, params=params)
            return response.json()
        except Exception as e:
            logger.error(f"Error getting user sessions: {str(e)}")
            raise
    
    def get_users(self) -> List[Dict]:
        """
        Get user list
        
        Returns:
            List with user information
        """
        try:
            response = self._make_request('GET', '/user/full')
            return response.json()
        except Exception as e:
            logger.error(f"Error getting users: {str(e)}")
            raise
    
    def deallocate_analyzer_license(self, allocation_id: str) -> bool:
        """
        Deallocate Analyzer license
        
        Args:
            allocation_id: ID of allocation to be removed
            
        Returns:
            True if deallocation successful
        """
        try:
            response = self._make_request('DELETE', f'/license/analyzeraccesstype/{allocation_id}')
            logger.info(f"Analyzer license {allocation_id} deallocated successfully")
            return True
        except Exception as e:
            logger.error(f"Error deallocating license {allocation_id}: {str(e)}")
            raise
    
    def deallocate_user_license(self, allocation_id: str) -> bool:
        """
        Deallocate user license
        
        Args:
            allocation_id: ID of allocation to be removed
            
        Returns:
            True if deallocation successful
        """
        try:
            response = self._make_request('DELETE', f'/license/useraccesstype/{allocation_id}')
            logger.info(f"User license {allocation_id} deallocated successfully")
            return True
        except Exception as e:
            logger.error(f"Error deallocating license {allocation_id}: {str(e)}")
            raise
    
    def get_app_objects(self, app_id: str = None) -> List[Dict]:
        """
        Get application objects to check last access
        
        Args:
            app_id: Specific application ID (optional)
            
        Returns:
            List with application objects
        """
        try:
            endpoint = '/app/object/full'
            params = {}
            if app_id:
                params['filter'] = f"app.id eq {app_id}"
            
            response = self._make_request('GET', endpoint, params=params)
            return response.json()
        except Exception as e:
            logger.error(f"Error getting application objects: {str(e)}")
            raise