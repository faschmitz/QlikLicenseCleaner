#!/usr/bin/env python3
"""
QlikSense License Cleaner
Main script for automatic deallocation of unused licenses
"""

import sys
import os
import yaml
import click
import json
from datetime import datetime
from typing import Dict, List

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from qrs_client import QRSClient
from license_manager import LicenseManager, LicenseCleanupResult
from logger_config import setup_logging, get_logger


def load_config(config_file: str) -> Dict:
    """
    Load configuration from YAML file
    
    Args:
        config_file: Path to configuration file
        
    Returns:
        Dictionary with configuration
    """
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        return config
    except FileNotFoundError:
        click.echo(f"Error: Configuration file '{config_file}' not found", err=True)
        sys.exit(1)
    except yaml.YAMLError as e:
        click.echo(f"Error loading configuration: {str(e)}", err=True)
        sys.exit(1)


def create_qrs_client(config: Dict) -> QRSClient:
    """
    Create QRS client based on configuration
    
    Args:
        config: System configuration
        
    Returns:
        Configured QRS client
    """
    qlik_config = config['qliksense']
    
    return QRSClient(
        server_url=qlik_config['server_url'],
        port=qlik_config.get('qrs_port', 4242),
        client_cert=qlik_config['certificates'].get('client_cert'),
        client_key=qlik_config['certificates'].get('client_key'),
        ca_cert=qlik_config['certificates'].get('ca_cert'),
        verify_ssl=qlik_config.get('verify_ssl', False),
        user=qlik_config.get('user')
    )


def print_summary(result: LicenseCleanupResult, dry_run: bool = False) -> None:
    """
    Print results summary
    
    Args:
        result: Cleanup result
        dry_run: If executed in dry-run mode
    """
    click.echo("\n" + "="*60)
    click.echo("EXECUTION SUMMARY")
    click.echo("="*60)
    
    if dry_run:
        click.echo("🔍 DRY-RUN MODE - Simulation only")
        click.echo()
    
    click.echo(f"📊 Licenses checked: {result.total_licenses_checked}")
    click.echo(f"👤 Inactive users found: {result.inactive_users_found}")
    
    if dry_run:
        click.echo(f"🎯 Licenses that would be deallocated: {result.licenses_deallocated}")
    else:
        click.echo(f"✅ Licenses deallocated: {result.licenses_deallocated}")
    
    if result.errors:
        click.echo(f"❌ Errors: {len(result.errors)}")
    
    # Show processed users
    if result.deallocated_users:
        click.echo(f"\n📋 {'Users that would be affected:' if dry_run else 'Affected users:'}")
        for user in result.deallocated_users:
            status_icon = "🟡" if dry_run else "✅"
            click.echo(f"  {status_icon} {user.user_name}@{user.user_domain} "
                      f"({user.license_type}, {user.days_inactive} days inactive)")
    
    # Show errors if any
    if result.errors:
        click.echo(f"\n❌ Errors found:")
        for error in result.errors:
            click.echo(f"  • {error}")
    
    click.echo("="*60)


def export_results(result: LicenseCleanupResult, output_file: str, config: Dict) -> None:
    """
    Export results to JSON file
    
    Args:
        result: Cleanup result
        output_file: Output file path
        config: System configuration
    """
    try:
        export_data = {
            'timestamp': datetime.now().isoformat(),
            'config': {
                'inactive_days': config['license_cleanup']['inactive_days'],
                'license_types': config['license_cleanup']['license_types'],
                'dry_run': config['license_cleanup']['dry_run']
            },
            'summary': {
                'total_licenses_checked': result.total_licenses_checked,
                'inactive_users_found': result.inactive_users_found,
                'licenses_deallocated': result.licenses_deallocated,
                'errors_count': len(result.errors)
            },
            'deallocated_users': [
                {
                    'user_name': user.user_name,
                    'user_domain': user.user_domain,
                    'license_type': user.license_type,
                    'days_inactive': user.days_inactive,
                    'last_access_date': user.last_access_date.isoformat() if user.last_access_date else None,
                    'allocated_date': user.allocated_date.isoformat() if user.allocated_date else None
                }
                for user in result.deallocated_users
            ],
            'errors': result.errors
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        
        click.echo(f"📄 Results exported to: {output_file}")
        
    except Exception as e:
        click.echo(f"Error exporting results: {str(e)}", err=True)


@click.command()
@click.option('--config', '-c', default='config.yaml', 
              help='Path to configuration file (default: config.yaml)')
@click.option('--dry-run', is_flag=True, 
              help='Execute in simulation mode (does not deallocate licenses)')
@click.option('--inactive-days', type=int, 
              help='Override inactive days from configuration')
@click.option('--license-types', multiple=True, 
              help='License types to process (analyzer, professional)')
@click.option('--export', '-e', 
              help='Export results to JSON file')
@click.option('--verbose', '-v', is_flag=True, 
              help='Enable detailed output')
@click.option('--test-connection', is_flag=True,
              help='Only test connection to QRS API')
def main(config, dry_run, inactive_days, license_types, export, verbose, test_connection):
    """
    QlikSense License Cleaner - Deallocate unused licenses
    
    This script connects to QlikSense QRS API and identifies users who haven't
    accessed the system for a configurable period, deallocating their licenses.
    """
    try:
        # Load configuration
        config_data = load_config(config)
        
        # Apply command line overrides
        if dry_run:
            config_data['license_cleanup']['dry_run'] = True
        
        if inactive_days:
            config_data['license_cleanup']['inactive_days'] = inactive_days
        
        if license_types:
            config_data['license_cleanup']['license_types'] = list(license_types)
        
        if verbose:
            config_data['logging']['level'] = 'DEBUG'
        
        # Configure logging
        setup_logging(config_data)
        logger = get_logger(__name__)
        
        click.echo("🚀 QlikSense License Cleaner")
        click.echo(f"📁 Configuration: {config}")
        click.echo(f"🔧 Dry-run mode: {'Yes' if config_data['license_cleanup']['dry_run'] else 'No'}")
        click.echo(f"📅 Inactive days: {config_data['license_cleanup']['inactive_days']}")
        click.echo(f"🎫 License types: {', '.join(config_data['license_cleanup']['license_types'])}")
        click.echo()
        
        # Create QRS client
        logger.info("Initializing QRS client...")
        qrs_client = create_qrs_client(config_data)
        
        # Test connection if requested
        if test_connection:
            click.echo("🔌 Testing QRS API connection...")
            if qrs_client.test_connection():
                click.echo("✅ Connection established successfully!")
                return
            else:
                click.echo("❌ Connection failed!")
                sys.exit(1)
        
        # Create license manager
        logger.info("Initializing license manager...")
        license_manager = LicenseManager(qrs_client, config_data)
        
        # Execute cleanup
        click.echo("🔄 Executing license cleanup...")
        result = license_manager.run_cleanup()
        
        # Show results
        print_summary(result, config_data['license_cleanup']['dry_run'])
        
        # Export results if requested
        if export:
            export_results(result, export, config_data)
        
        # Exit status
        if result.errors:
            logger.warning(f"Execution completed with {len(result.errors)} errors")
            sys.exit(1)
        else:
            logger.info("Execution completed successfully")
            
    except KeyboardInterrupt:
        click.echo("\n⚠️  Operation cancelled by user")
        sys.exit(1)
    except Exception as e:
        click.echo(f"\n❌ Error during execution: {str(e)}", err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()