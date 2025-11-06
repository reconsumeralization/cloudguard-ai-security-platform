#!/usr/bin/env python3
"""
Webhook Integration - Trigger scans from external events
Supports webhooks from Git, CI/CD, file servers, etc.
"""

import asyncio
from pathlib import Path
from typing import Dict, Optional, Callable
import json
from aiohttp import web
import hmac
import hashlib

from .orchestrator import IntelligentOrchestrator
from .parallel_processor import ParallelProcessor, Priority


class WebhookServer:
    """
    HTTP server that receives webhooks and triggers scans
    """
    
    def __init__(
        self,
        port: int = 8080,
        secret: Optional[str] = None,
        processor: Optional[ParallelProcessor] = None,
        callback: Optional[Callable] = None
    ):
        self.port = port
        self.secret = secret
        self.processor = processor or ParallelProcessor(max_workers=4)
        self.callback = callback
        
        self.app = web.Application()
        self._setup_routes()
        
        # Statistics
        self.stats = {
            'webhooks_received': 0,
            'webhooks_processed': 0,
            'webhooks_rejected': 0,
        }
    
    def _setup_routes(self):
        """Setup HTTP routes"""
        self.app.router.add_post('/webhook/scan', self.handle_scan_webhook)
        self.app.router.add_post('/webhook/github', self.handle_github_webhook)
        self.app.router.add_post('/webhook/gitlab', self.handle_gitlab_webhook)
        self.app.router.add_get('/health', self.handle_health)
        self.app.router.add_get('/stats', self.handle_stats)
    
    def _verify_signature(self, payload: bytes, signature: str) -> bool:
        """Verify webhook signature"""
        if not self.secret:
            return True  # No signature verification if no secret set
        
        expected = hmac.new(
            self.secret.encode(),
            payload,
            hashlib.sha256
        ).hexdigest()
        
        return hmac.compare_digest(f"sha256={expected}", signature)
    
    async def handle_scan_webhook(self, request: web.Request) -> web.Response:
        """Handle generic scan webhook"""
        self.stats['webhooks_received'] += 1
        
        # Verify signature if provided
        signature = request.headers.get('X-Webhook-Signature')
        if signature:
            payload = await request.read()
            if not self._verify_signature(payload, signature):
                self.stats['webhooks_rejected'] += 1
                return web.json_response(
                    {'error': 'Invalid signature'},
                    status=401
                )
        
        # Parse JSON body
        try:
            data = await request.json()
        except json.JSONDecodeError:
            return web.json_response(
                {'error': 'Invalid JSON'},
                status=400
            )
        
        # Extract file paths
        files = data.get('files', [])
        priority = data.get('priority', 'normal')
        metadata = data.get('metadata', {})
        
        if not files:
            return web.json_response(
                {'error': 'No files specified'},
                status=400
            )
        
        # Map priority
        priority_map = {
            'critical': Priority.CRITICAL,
            'high': Priority.HIGH,
            'normal': Priority.NORMAL,
            'low': Priority.LOW,
        }
        
        # Add tasks to processor
        for file_path in files:
            path = Path(file_path)
            if path.exists():
                await self.processor.add_task(
                    path,
                    priority=priority_map.get(priority, Priority.NORMAL),
                    metadata=metadata
                )
        
        self.stats['webhooks_processed'] += 1
        
        return web.json_response({
            'status': 'success',
            'files_queued': len(files)
        })
    
    async def handle_github_webhook(self, request: web.Request) -> web.Response:
        """Handle GitHub push webhook"""
        self.stats['webhooks_received'] += 1
        
        # Verify GitHub signature
        signature = request.headers.get('X-Hub-Signature-256')
        if signature and self.secret:
            payload = await request.read()
            if not self._verify_signature(payload, signature):
                self.stats['webhooks_rejected'] += 1
                return web.json_response(
                    {'error': 'Invalid signature'},
                    status=401
                )
        
        data = await request.json()
        
        # Extract files from push event
        files = []
        for commit in data.get('commits', []):
            files.extend(commit.get('added', []))
            files.extend(commit.get('modified', []))
        
        # Process files
        for file_path in files:
            path = Path(data.get('repository', {}).get('name', '')) / file_path
            if path.exists():
                await self.processor.add_task(path, Priority.HIGH)
        
        self.stats['webhooks_processed'] += 1
        
        return web.json_response({
            'status': 'success',
            'files_queued': len(files)
        })
    
    async def handle_gitlab_webhook(self, request: web.Request) -> web.Response:
        """Handle GitLab push webhook"""
        self.stats['webhooks_received'] += 1
        
        # Verify GitLab token
        token = request.headers.get('X-Gitlab-Token')
        if token and self.secret and token != self.secret:
            self.stats['webhooks_rejected'] += 1
            return web.json_response(
                {'error': 'Invalid token'},
                status=401
            )
        
        data = await request.json()
        
        # Extract files
        files = []
        for commit in data.get('commits', []):
            files.extend(commit.get('added', []))
            files.extend(commit.get('modified', []))
        
        # Process files
        for file_path in files:
            path = Path(file_path)
            if path.exists():
                await self.processor.add_task(path, Priority.HIGH)
        
        self.stats['webhooks_processed'] += 1
        
        return web.json_response({
            'status': 'success',
            'files_queued': len(files)
        })
    
    async def handle_health(self, request: web.Request) -> web.Response:
        """Health check endpoint"""
        return web.json_response({
            'status': 'healthy',
            'processor_running': self.processor.running
        })
    
    async def handle_stats(self, request: web.Request) -> web.Response:
        """Stats endpoint"""
        processor_stats = self.processor.get_stats()
        
        return web.json_response({
            'webhook_stats': self.stats,
            'processor_stats': processor_stats
        })
    
    async def start(self):
        """Start webhook server"""
        # Start processor
        if not self.processor.running:
            self.processor.start()
        
        # Start HTTP server
        runner = web.AppRunner(self.app)
        await runner.setup()
        
        site = web.TCPSite(runner, '0.0.0.0', self.port)
        await site.start()
        
        print(f"\n{'='*60}")
        print("🔗 WEBHOOK SERVER STARTED")
        print(f"{'='*60}")
        print(f"Port: {self.port}")
        print(f"Signature verification: {'✓ Enabled' if self.secret else '✗ Disabled'}")
        print(f"\nEndpoints:")
        print(f"  POST /webhook/scan   - Generic scan webhook")
        print(f"  POST /webhook/github - GitHub push webhook")
        print(f"  POST /webhook/gitlab - GitLab push webhook")
        print(f"  GET  /health         - Health check")
        print(f"  GET  /stats          - Statistics")
        print(f"{'='*60}\n")
        
        # Keep running
        try:
            await asyncio.Event().wait()
        except KeyboardInterrupt:
            print("\nShutting down webhook server...")
            await self.processor.stop()


async def main():
    """CLI for webhook server"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Flag Finder Webhook Server")
    parser.add_argument('--port', type=int, default=8080, help='Port to listen on')
    parser.add_argument('--secret', help='Webhook secret for signature verification')
    parser.add_argument('--workers', type=int, default=4, help='Number of scan workers')
    
    args = parser.parse_args()
    
    # Create processor
    processor = ParallelProcessor(max_workers=args.workers)
    
    # Create webhook server
    server = WebhookServer(
        port=args.port,
        secret=args.secret,
        processor=processor
    )
    
    await server.start()


if __name__ == '__main__':
    asyncio.run(main())

