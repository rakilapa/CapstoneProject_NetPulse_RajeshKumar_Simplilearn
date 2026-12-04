"""
Async probe demo showing concurrent vs sequential device probing.

This module demonstrates how asyncio enables concurrent waiting without blocking,
compared to sequential probes that would block while waiting for each probe to complete.
"""

import asyncio
import time
from app.repository import InMemoryDeviceRepository
from app.service import DeviceService
from app.models import DeviceRegister


async def demo_sequential_probes():
    """Demo: Sequential probing blocks while waiting for each probe."""
    print("\n=== SEQUENTIAL PROBE DEMO ===")
    print("Probing devices one at a time (blocking wait)\n")
    
    # Setup
    repository = InMemoryDeviceRepository()
    service = DeviceService(repository)
    
    # Register test devices
    for i in range(3):
        service.register_device(DeviceRegister(
            device_id=f"router-{i}",
            device_type="router",
            ipv4_address=f"192.168.1.{i}"
        ))
    
    # Sequential probes
    start_time = time.time()
    for device_id in ["router-0", "router-1", "router-2"]:
        print(f"Probing {device_id}...")
        result = await service.probe_device(device_id)
        print(f"  Result: {result.device_id} - Response time: {result.response_time_ms:.1f}ms\n")
    
    elapsed = time.time() - start_time
    print(f"Sequential total time: {elapsed:.2f}s\n")
    return elapsed


async def demo_concurrent_probes():
    """Demo: Concurrent probing waits on multiple tasks simultaneously."""
    print("\n=== CONCURRENT PROBE DEMO ===")
    print("Probing all devices concurrently (non-blocking wait)\n")
    
    # Setup
    repository = InMemoryDeviceRepository()
    service = DeviceService(repository)
    
    # Register test devices
    for i in range(3):
        service.register_device(DeviceRegister(
            device_id=f"switch-{i}",
            device_type="switch",
            ipv4_address=f"192.168.2.{i}"
        ))
    
    # Concurrent probes
    start_time = time.time()
    
    # Create all probe tasks concurrently
    probe_tasks = [
        service.probe_device("switch-0"),
        service.probe_device("switch-1"),
        service.probe_device("switch-2")
    ]
    
    # Wait for all to complete
    results = await asyncio.gather(*probe_tasks)
    
    for result in results:
        print(f"Probed {result.device_id} - Response time: {result.response_time_ms:.1f}ms")
    
    elapsed = time.time() - start_time
    print(f"\nConcurrent total time: {elapsed:.2f}s\n")
    return elapsed


async def main():
    """Run both demos and compare performance."""
    print("=" * 60)
    print("NetPulse Async Probe Demonstration")
    print("=" * 60)
    print("\nThis demo shows the difference between sequential and concurrent")
    print("probes using asyncio. Each probe simulates 100-500ms network wait.")
    
    seq_time = await demo_sequential_probes()
    conc_time = await demo_concurrent_probes()
    
    print("=" * 60)
    print("PERFORMANCE COMPARISON")
    print("=" * 60)
    print(f"Sequential total time: {seq_time:.2f}s")
    print(f"Concurrent total time: {conc_time:.2f}s")
    print(f"Speedup: {seq_time / conc_time:.1f}x faster with concurrent probing")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
