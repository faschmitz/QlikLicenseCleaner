#!/bin/bash

# QlikSense License Cleaner - Execution Script
# This script facilitates the execution of the license cleaner

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_SCRIPT="$SCRIPT_DIR/qlik_license_cleaner.py"
CONFIG_FILE="$SCRIPT_DIR/config.yaml"
REPORTS_DIR="$SCRIPT_DIR/reports"

# Function to display help
show_help() {
    echo -e "${BLUE}QlikSense License Cleaner - Execution Script${NC}"
    echo ""
    echo "Usage: $0 [OPTION]"
    echo ""
    echo "Options:"
    echo "  -h, --help          Show this help"
    echo "  -t, --test          Test connection to QRS API"
    echo "  -d, --dry-run       Execute in simulation mode"
    echo "  -r, --real          Execute real deallocation (CAUTION!)"
    echo "  -s, --schedule      Execute with scheduled report"
    echo "  -v, --verbose       Execute with detailed output"
    echo "  --days NUMBER       Set inactive days"
    echo "  --config FILE       Use specific configuration file"
    echo ""
    echo "Examples:"
    echo "  $0 --test                    # Test connection"
    echo "  $0 --dry-run                 # Simulation"
    echo "  $0 --real --days 45          # Real execution with 45 days"
    echo "  $0 --schedule                # Scheduled execution with report"
}

# Function to check prerequisites
check_prerequisites() {
    echo -e "${BLUE}Checking prerequisites...${NC}"
    
    # Check Python
    if ! command -v python3 &> /dev/null; then
        echo -e "${RED}❌ Python3 not found${NC}"
        exit 1
    fi
    
    # Check main script
    if [ ! -f "$PYTHON_SCRIPT" ]; then
        echo -e "${RED}❌ Main script not found: $PYTHON_SCRIPT${NC}"
        exit 1
    fi
    
    # Check configuration file
    if [ ! -f "$CONFIG_FILE" ]; then
        echo -e "${RED}❌ Configuration file not found: $CONFIG_FILE${NC}"
        exit 1
    fi
    
    # Check Python dependencies
    if ! python3 -c "import requests, yaml, click" &> /dev/null; then
        echo -e "${YELLOW}⚠️  Installing dependencies...${NC}"
        pip3 install -r "$SCRIPT_DIR/requirements.txt"
    fi
    
    echo -e "${GREEN}✅ Prerequisites checked${NC}"
}

# Function to create reports directory
setup_reports_dir() {
    if [ ! -d "$REPORTS_DIR" ]; then
        mkdir -p "$REPORTS_DIR"
        echo -e "${GREEN}📁 Reports directory created: $REPORTS_DIR${NC}"
    fi
}

# Function to execute with output capture
run_cleaner() {
    local args=("$@")
    local timestamp=$(date +"%Y-%m-%d_%H-%M-%S")
    local log_file="$SCRIPT_DIR/logs/execution_$timestamp.log"
    
    echo -e "${BLUE}🚀 Executing QlikSense License Cleaner...${NC}"
    echo -e "${BLUE}📝 Execution log: $log_file${NC}"
    echo ""
    
    # Execute Python script
    python3 "$PYTHON_SCRIPT" "${args[@]}" 2>&1 | tee "$log_file"
    local exit_code=${PIPESTATUS[0]}
    
    if [ $exit_code -eq 0 ]; then
        echo -e "${GREEN}✅ Execution completed successfully${NC}"
    else
        echo -e "${RED}❌ Execution failed (code: $exit_code)${NC}"
    fi
    
    return $exit_code
}

# Function for scheduled execution
run_scheduled() {
    echo -e "${BLUE}⏰ Scheduled execution started${NC}"
    
    local timestamp=$(date +"%Y-%m-%d_%H-%M-%S")
    local report_file="$REPORTS_DIR/scheduled_report_$timestamp.json"
    
    # Execute with report
    run_cleaner --export "$report_file" "$@"
    local exit_code=$?
    
    if [ $exit_code -eq 0 ] && [ -f "$report_file" ]; then
        echo -e "${GREEN}📄 Report generated: $report_file${NC}"
        
        # Show report summary
        if command -v jq &> /dev/null; then
            echo -e "${BLUE}📊 Execution summary:${NC}"
            jq -r '.summary | to_entries[] | "  \(.key): \(.value)"' "$report_file"
        fi
    fi
    
    return $exit_code
}

# Main function
main() {
    local test_mode=false
    local dry_run=false
    local real_mode=false
    local scheduled=false
    local verbose=false
    local days=""
    local config_arg=""
    local extra_args=()
    
    # Parse arguments
    while [[ $# -gt 0 ]]; do
        case $1 in
            -h|--help)
                show_help
                exit 0
                ;;
            -t|--test)
                test_mode=true
                shift
                ;;
            -d|--dry-run)
                dry_run=true
                shift
                ;;
            -r|--real)
                real_mode=true
                shift
                ;;
            -s|--schedule)
                scheduled=true
                shift
                ;;
            -v|--verbose)
                verbose=true
                shift
                ;;
            --days)
                days="$2"
                shift 2
                ;;
            --config)
                config_arg="$2"
                CONFIG_FILE="$2"
                shift 2
                ;;
            *)
                extra_args+=("$1")
                shift
                ;;
        esac
    done
    
    # Banner
    echo -e "${BLUE}"
    echo "╔════════════════════════════════════════════════╗"
    echo "║          QlikSense License Cleaner             ║"
    echo "║                Execution Script                ║"
    echo "╚════════════════════════════════════════════════╝"
    echo -e "${NC}"
    
    # Check prerequisites
    check_prerequisites
    
    # Configure arguments
    local args=()
    
    if [ "$config_arg" != "" ]; then
        args+=(--config "$config_arg")
    fi
    
    if [ "$verbose" = true ]; then
        args+=(--verbose)
    fi
    
    if [ "$days" != "" ]; then
        args+=(--inactive-days "$days")
    fi
    
    # Add extra arguments
    args+=("${extra_args[@]}")
    
    # Execute based on mode
    if [ "$test_mode" = true ]; then
        echo -e "${YELLOW}🔌 Testing QRS API connection...${NC}"
        run_cleaner --test-connection "${args[@]}"
        
    elif [ "$scheduled" = true ]; then
        setup_reports_dir
        run_scheduled "${args[@]}"
        
    elif [ "$real_mode" = true ]; then
        echo -e "${RED}⚠️  REAL MODE - Licenses will be deallocated!${NC}"
        echo -e "${YELLOW}Press ENTER to continue or Ctrl+C to cancel...${NC}"
        read
        run_cleaner "${args[@]}"
        
    else
        # Dry-run mode by default
        echo -e "${GREEN}🧪 Executing in simulation mode (dry-run)${NC}"
        run_cleaner --dry-run "${args[@]}"
    fi
}

# Execute main function with all arguments
main "$@"