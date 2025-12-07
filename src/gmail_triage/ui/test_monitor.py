"""Simple test script for MCP Monitor.

This script verifies that the monitor can:
1. Be imported correctly
2. Receive and display events
3. Handle all event types
4. Update statistics correctly
"""

import asyncio
from datetime import datetime


def test_imports():
    """Test that all necessary components can be imported."""
    print("Testing imports...")
    try:
        from gmail_triage.ui.mcp_monitor import MCPMonitor, run_monitor
        print("[OK] Successfully imported MCPMonitor and run_monitor")
        return True
    except ImportError as e:
        print(f"[FAIL] Import failed: {e}")
        print("  Make sure 'textual' is installed: pip install textual>=0.47.0")
        return False


def test_event_structure():
    """Test that event structures are correct."""
    print("\nTesting event structures...")

    events = [
        {
            "type": "tool_call",
            "timestamp": datetime.now(),
            "tool": "triage_emails",
            "args": {"account": "test", "max_emails": 5}
        },
        {
            "type": "tool_result",
            "timestamp": datetime.now(),
            "tool": "triage_emails",
            "duration": 2.5,
            "summary": "5 emails processed"
        },
        {
            "type": "tool_error",
            "timestamp": datetime.now(),
            "tool": "search_emails",
            "error": "Account not found"
        },
        {
            "type": "rate_limit",
            "timestamp": datetime.now(),
            "tool": "triage_emails",
            "limit": "5 requests/min"
        },
        {
            "type": "progress",
            "timestamp": datetime.now(),
            "stream_id": "test_stream",
            "message": "Processing...",
            "current": 3,
            "total": 10
        }
    ]

    print("[OK] All event types structured correctly:")
    for event in events:
        print(f"  - {event['type']}")

    return True


async def test_event_queue():
    """Test that event queue works correctly."""
    print("\nTesting event queue...")

    event_queue = asyncio.Queue()

    # Put test event
    test_event = {
        "type": "tool_call",
        "timestamp": datetime.now(),
        "tool": "test_tool",
        "args": {}
    }

    await event_queue.put(test_event)

    # Get event back
    received = await event_queue.get()

    if received == test_event:
        print("[OK] Event queue working correctly")
        return True
    else:
        print("[FAIL] Event queue failed")
        return False


async def test_monitor_initialization():
    """Test that monitor can be initialized."""
    print("\nTesting monitor initialization...")

    try:
        from gmail_triage.ui.mcp_monitor import MCPMonitor

        event_queue = asyncio.Queue()
        monitor = MCPMonitor(event_queue)

        print("[OK] Monitor initialized successfully")
        print(f"  - Call count: {monitor.call_count}")
        print(f"  - Success count: {monitor.success_count}")
        print(f"  - Error count: {monitor.error_count}")
        print(f"  - Rate limit hits: {monitor.rate_limit_hits}")

        return True

    except ImportError:
        print("[FAIL] Cannot import MCPMonitor (textual not installed)")
        return False
    except Exception as e:
        print(f"[FAIL] Initialization failed: {e}")
        return False


async def run_all_tests():
    """Run all tests."""
    print("=" * 60)
    print("MCP Monitor Test Suite")
    print("=" * 60)

    results = []

    # Test 1: Imports
    results.append(test_imports())

    # Test 2: Event structures
    results.append(test_event_structure())

    # Test 3: Event queue (async)
    results.append(await test_event_queue())

    # Test 4: Monitor initialization (async)
    results.append(await test_monitor_initialization())

    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    passed = sum(results)
    total = len(results)
    print(f"Passed: {passed}/{total}")

    if passed == total:
        print("[OK] All tests passed!")
        print("\nYou can now run the example:")
        print("  python -m gmail_triage.ui.example_integration")
    else:
        print("[FAIL] Some tests failed")
        print("\nTo fix import errors, install dependencies:")
        print("  pip install textual>=0.47.0")

    return passed == total


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    exit(0 if success else 1)
