#!/usr/bin/env python3
"""
Test script for Moneypenny Backend API
Tests all endpoints and basic functionality
"""
import requests
import json
from datetime import datetime, timedelta

# Configuration
BASE_URL = "http://localhost:8000"
API_V1 = f"{BASE_URL}/api/v1"

# Colors for output
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"

def print_header(text: str):
    print(f"\n{BLUE}{'='*60}")
    print(f"  {text}")
    print(f"{'='*60}{RESET}\n")

def print_success(text: str):
    print(f"{GREEN}✓ {text}{RESET}")

def print_error(text: str):
    print(f"{RED}✗ {text}{RESET}")

def print_info(text: str):
    print(f"{YELLOW}ℹ {text}{RESET}")

# ============== SYSTEM TESTS ==============

def test_health():
    """Test health check endpoint"""
    print_header("Testing System Health")
    
    try:
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code == 200:
            print_success("Health check passed")
            print(f"Response: {json.dumps(response.json(), indent=2)}")
            return True
        else:
            print_error(f"Health check failed with status {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Connection error: {e}")
        return False

def test_status():
    """Test status endpoint"""
    print_header("Testing System Status")
    
    try:
        response = requests.get(f"{BASE_URL}/status")
        if response.status_code == 200:
            data = response.json()
            print_success("Status check passed")
            print(f"Response: {json.dumps(data, indent=2)}")
            
            if not data.get("nextcloud_configured"):
                print_error("Nextcloud not configured! Check .env file")
                return False
            return True
        else:
            print_error(f"Status check failed with status {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Connection error: {e}")
        return False

# ============== ITEMS/TASKS TESTS ==============

def test_capture_item():
    """Test capturing a new task"""
    print_header("Testing Item Capture")
    
    payload = {
        "title": "Test Task - Cleanup meeting notes",
        "description": "Organize and clean up notes from the morning meeting",
        "due_date": None,
        "due_in_days": 3,
        "reminder_days_before": 1,
        "soft_deadline": True,
        "confidence": 0.85,
        "source_text": "Ricordami tra 3 giorni di pulire gli appunti della riunione"
    }
    
    try:
        response = requests.post(f"{API_V1}/items/capture", json=payload)
        if response.status_code == 201:
            data = response.json()
            print_success(f"Task captured: {data.get('task_id')}")
            print(f"Response: {json.dumps(data, indent=2)}")
            return data.get("task_id")
        else:
            print_error(f"Capture failed with status {response.status_code}")
            print(f"Response: {response.text}")
            return None
    except Exception as e:
        print_error(f"Request error: {e}")
        return None

def test_list_items():
    """Test listing tasks"""
    print_header("Testing Item List")
    
    try:
        response = requests.get(f"{API_V1}/items/list")
        if response.status_code == 200:
            data = response.json()
            total = data.get("total", 0)
            print_success(f"Listed {total} items")
            print(f"Response: {json.dumps(data, indent=2)}")
            return True
        else:
            print_error(f"List failed with status {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Request error: {e}")
        return False

def test_search_items():
    """Test searching items"""
    print_header("Testing Item Search")
    
    query = "cleanup"
    try:
        response = requests.get(f"{API_V1}/items/search", params={"q": query})
        if response.status_code == 200:
            data = response.json()
            total = data.get("total", 0)
            print_success(f"Search found {total} results for '{query}'")
            print(f"Response: {json.dumps(data, indent=2)}")
            return True
        else:
            print_error(f"Search failed with status {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Request error: {e}")
        return False

def test_overdue_items():
    """Test getting overdue items"""
    print_header("Testing Overdue Items")
    
    try:
        response = requests.get(f"{API_V1}/items/overdue")
        if response.status_code == 200:
            data = response.json()
            total = data.get("total", 0)
            print_success(f"Found {total} overdue items")
            print(f"Response: {json.dumps(data, indent=2)}")
            return True
        else:
            print_error(f"Request failed with status {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Request error: {e}")
        return False

# ============== EVENTS TESTS ==============

def test_create_event():
    """Test creating an event"""
    print_header("Testing Event Creation")
    
    now = datetime.now()
    start_time = (now + timedelta(hours=2)).isoformat()
    end_time = (now + timedelta(hours=3)).isoformat()
    
    payload = {
        "title": "Test Meeting - Moneypenny Sync",
        "description": "Testing the Moneypenny backend integration",
        "start_time": start_time,
        "end_time": end_time,
        "location": "Virtual - Zoom",
        "reminder_minutes_before": 15
    }
    
    try:
        response = requests.post(f"{API_V1}/events/create", json=payload)
        if response.status_code == 201:
            data = response.json()
            print_success(f"Event created: {data.get('event_id')}")
            print(f"Response: {json.dumps(data, indent=2)}")
            return data.get("event_id")
        else:
            print_error(f"Create failed with status {response.status_code}")
            print(f"Response: {response.text}")
            return None
    except Exception as e:
        print_error(f"Request error: {e}")
        return None

def test_list_events():
    """Test listing events"""
    print_header("Testing Event List")
    
    try:
        response = requests.get(f"{API_V1}/events/list")
        if response.status_code == 200:
            data = response.json()
            total = data.get("total", 0)
            print_success(f"Listed {total} events")
            print(f"Response: {json.dumps(data, indent=2)}")
            return True
        else:
            print_error(f"List failed with status {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Request error: {e}")
        return False

def test_today_events():
    """Test getting today's events"""
    print_header("Testing Today Events")
    
    try:
        response = requests.get(f"{API_V1}/events/today")
        if response.status_code == 200:
            data = response.json()
            total = data.get("total", 0)
            print_success(f"Found {total} events for today")
            print(f"Response: {json.dumps(data, indent=2)}")
            return True
        else:
            print_error(f"Request failed with status {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Request error: {e}")
        return False

# ============== NOTES TESTS ==============

def test_save_note():
    """Test saving a note"""
    print_header("Testing Note Save")
    
    payload = {
        "title": "Test Note - API Documentation",
        "content": "# Testing Notes\n\n- API is working\n- CalDAV integration active\n- WebDAV ready for notes",
        "category": "Testing"
    }
    
    try:
        response = requests.post(f"{API_V1}/notes/save", json=payload)
        if response.status_code == 201:
            data = response.json()
            print_success(f"Note saved: {data.get('note_id')}")
            print(f"Response: {json.dumps(data, indent=2)}")
            return data.get("note_id")
        else:
            print_error(f"Save failed with status {response.status_code}")
            print(f"Response: {response.text}")
            return None
    except Exception as e:
        print_error(f"Request error: {e}")
        return None

def test_list_notes():
    """Test listing notes"""
    print_header("Testing Note List")
    
    try:
        response = requests.get(f"{API_V1}/notes/list")
        if response.status_code == 200:
            data = response.json()
            total = data.get("total", 0)
            print_success(f"Listed {total} notes")
            print(f"Response: {json.dumps(data, indent=2)}")
            return True
        else:
            print_error(f"List failed with status {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Request error: {e}")
        return False

# ============== BRIEFING TESTS ==============

def test_daily_briefing():
    """Test getting daily briefing"""
    print_header("Testing Daily Briefing")
    
    try:
        response = requests.get(f"{API_V1}/briefing/daily")
        if response.status_code == 200:
            data = response.json()
            print_success("Daily briefing generated")
            print(f"Response: {json.dumps(data, indent=2)}")
            return True
        else:
            print_error(f"Request failed with status {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Request error: {e}")
        return False

def test_upcoming_briefing():
    """Test getting upcoming briefing"""
    print_header("Testing Upcoming Briefing")
    
    try:
        response = requests.get(f"{API_V1}/briefing/upcoming", params={"days": 7})
        if response.status_code == 200:
            data = response.json()
            print_success("Upcoming briefing generated (7 days)")
            print(f"Response: {json.dumps(data, indent=2)}")
            return True
        else:
            print_error(f"Request failed with status {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Request error: {e}")
        return False

# ============== MAIN ==============

def main():
    print(f"\n{BLUE}{'='*60}")
    print("  🤖 Moneypenny Backend - API Test Suite")
    print(f"{'='*60}{RESET}")
    print(f"Base URL: {BASE_URL}")
    print(f"API Version: v1\n")
    
    results = {
        "passed": 0,
        "failed": 0,
        "tests": {}
    }
    
    # System tests
    tests = [
        ("Health Check", test_health),
        ("Status Check", test_status),
        ("Capture Item", test_capture_item),
        ("List Items", test_list_items),
        ("Search Items", test_search_items),
        ("Overdue Items", test_overdue_items),
        ("Create Event", test_create_event),
        ("List Events", test_list_events),
        ("Today Events", test_today_events),
        ("Save Note", test_save_note),
        ("List Notes", test_list_notes),
        ("Daily Briefing", test_daily_briefing),
        ("Upcoming Briefing", test_upcoming_briefing),
    ]
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            if result:
                results["passed"] += 1
                results["tests"][test_name] = "PASSED"
            else:
                results["failed"] += 1
                results["tests"][test_name] = "FAILED"
        except Exception as e:
            print_error(f"Unexpected error in {test_name}: {e}")
            results["failed"] += 1
            results["tests"][test_name] = "ERROR"
    
    # Summary
    print_header("Test Summary")
    print(f"Total Tests:  {len(tests)}")
    print(f"{GREEN}Passed:      {results['passed']}{RESET}")
    print(f"{RED}Failed:      {results['failed']}{RESET}")
    
    print("\nDetailed Results:")
    for test_name, status in results["tests"].items():
        if status == "PASSED":
            print(f"  {GREEN}✓{RESET} {test_name}")
        else:
            print(f"  {RED}✗{RESET} {test_name}")
    
    print(f"\n{BLUE}{'='*60}{RESET}\n")
    
    return results["failed"] == 0

if __name__ == "__main__":
    import sys
    success = main()
    sys.exit(0 if success else 1)
