"""
Command-line interface for Metatest fault simulation.
"""

import sys
import os
import subprocess
import click
from pathlib import Path

from .. import enable as enable_metatest, disable as disable_metatest


@click.command()
@click.option('--config', '-c', default='config.yml', 
              help='Path to metatest configuration file')
@click.argument('test_command', nargs=-1, required=True)
def main(config: str, test_command: tuple):
    """
    Run tests with Metatest fault simulation.
    
    Examples:
        metatest pytest tests/
        metatest python -m unittest tests/
        metatest python -m pytest --verbose tests/api/
    """
    if not test_command:
        click.echo("Error: No test command provided", err=True)
        sys.exit(1)
    
    # Check if config file exists
    if not os.path.exists(config):
        click.echo(f"Warning: Configuration file '{config}' not found. Using defaults.")
    
    # Enable metatest before running tests
    try:
        click.echo(f"[Metatest] Enabling fault simulation with config: {config}")
        enable_metatest(config)
        
        # Construct and execute test command
        cmd = list(test_command)
        click.echo(f"[Metatest] Executing: {' '.join(cmd)}")

        # Run the test command
        result = subprocess.run(cmd)
        
        # Return the same exit code as the test command
        exit_code = result.returncode
        
    except Exception as e:
        click.echo(f"Error: Failed to run tests with metatest: {e}", err=True)
        exit_code = 1
        
    finally:
        # Always disable metatest to generate report
        try:
            disable_metatest()
        except Exception as e:
            click.echo(f"Warning: Failed to cleanly disable metatest: {e}", err=True)
    
    sys.exit(exit_code)


@click.group()
def cli():
    """Metatest - Fault Simulation for API Tests"""
    pass


@cli.command()
@click.option('--config', '-c', default='config.yml',
              help='Path to output configuration file')
def init(config: str):
    """Initialize a new metatest configuration file"""
    config_content = """faults:
  null_field:
    enabled: true
  missing_field:
    enabled: true
  empty_string:
    enabled: true
  empty_list:
    enabled: true
  invalid_data_type:
    enabled: false
  invalid_value:
    enabled: true
  http_method_change:
    enabled: false
  status_code_change:
    enabled: false
  delay_injection:
    enabled: false
    delay_ms: 500

endpoints:
  exclude:
    - '*/demo*'
    
tests:
  exclude:
    - '*demo*'

report:
  format: json
  output_path: "./reports/simulator-report.json"
"""
    
    try:
        # Create directory if it doesn't exist
        config_path = Path(config)
        config_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Write config file
        with open(config, 'w', encoding='utf-8') as f:
            f.write(config_content)
        
        click.echo(f"Created metatest configuration: {config}")
        click.echo("Edit this file to customize fault simulation settings.")
        
    except Exception as e:
        click.echo(f"Error: Failed to create configuration file: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option('--config', '-c', default='config.yml',
              help='Path to configuration file to validate')
def validate(config: str):
    """Validate metatest configuration file"""
    try:
        from ..config.config_loader import MetatestConfig
        
        if not os.path.exists(config):
            click.echo(f"Error: Configuration file '{config}' not found", err=True)
            sys.exit(1)
        
        # Try to load configuration
        config_obj = MetatestConfig(config)
        enabled_faults = config_obj.get_enabled_faults()
        
        click.echo(f"Configuration file '{config}' is valid")
        click.echo(f"Enabled faults: {[f.value for f in enabled_faults]}")
        click.echo(f"Excluded endpoints: {config_obj.excluded_endpoints}")
        click.echo(f"Excluded tests: {config_obj.excluded_tests}")
        click.echo(f"Report output: {config_obj.report_output_path}")
        
    except Exception as e:
        click.echo(f"Error: Invalid configuration file: {e}", err=True)
        sys.exit(1)


# Add commands to CLI group
cli.add_command(init)
cli.add_command(validate)

# Set up the CLI structure properly
def run_cli():
    """Entry point for the CLI"""
    # If called with arguments that look like a test command, use main
    # Otherwise use the CLI group for init/validate commands
    if len(sys.argv) > 1 and not sys.argv[1] in ['init', 'validate', '--help']:
        main()
    else:
        cli()

if __name__ == '__main__':
    run_cli()