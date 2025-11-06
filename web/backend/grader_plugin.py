#!/usr/bin/env python3
"""
Plugin-Based Grader System
Auto-discovers graders in graders/ directory

Contract:
    Each grader module must implement:
        def grade(files: dict, context: dict) -> tuple[int, dict]
    
    Where:
        files: {"main": "/path/to/submission.yaml", ...}
        context: {"team_id": 3, "challenge": "p1", "contest_id": 1}
        returns: (score: int, details: dict)
"""

import importlib
import importlib.util
import inspect
from pathlib import Path
from typing import Dict, Callable, List
import sys


class GraderPlugin:
    """Grader plugin wrapper"""
    
    def __init__(self, name: str, module_path: Path, grade_func: Callable):
        self.name = name
        self.module_path = module_path
        self.grade_func = grade_func
        self.version = getattr(grade_func, '__version__', '1.0.0')
        self.max_score = getattr(grade_func, 'MAX_SCORE', 200)
    
    def grade(self, files: Dict[str, str], context: Dict) -> Dict:
        """Execute grader with error handling"""
        try:
            score, details = self.grade_func(files, context)
            
            return {
                'score': score,
                'max_score': self.max_score,
                'details': details,
                'grader': self.name,
                'grader_version': self.version
            }
        
        except Exception as e:
            return {
                'score': 0,
                'max_score': self.max_score,
                'details': {
                    'error': f'Grader crashed: {str(e)}',
                    'breakdown': {},
                    'errors': [str(e)],
                    'warnings': []
                },
                'grader': self.name,
                'grader_version': self.version
            }
    
    def __repr__(self) -> str:
        return f"<GraderPlugin {self.name} v{self.version} max={self.max_score}>"


class GraderRegistry:
    """Auto-discover and manage grader plugins"""
    
    def __init__(self, graders_dir: Path):
        self.graders_dir = graders_dir
        self.plugins: Dict[str, GraderPlugin] = {}
        self.discover()
    
    def discover(self):
        """Auto-discover grader modules in graders/ directory"""
        if not self.graders_dir.exists():
            print(f"⚠️  Graders directory not found: {self.graders_dir}")
            return
        
        # Add graders dir to Python path if not already there
        graders_dir_str = str(self.graders_dir)
        if graders_dir_str not in sys.path:
            sys.path.insert(0, graders_dir_str)
        
        print(f"🔍 Discovering graders in: {self.graders_dir}")
        
        for filepath in self.graders_dir.glob("grade_*.py"):
            if filepath.stem == '__init__':
                continue
            
            self._load_grader(filepath)
        
        print(f"✅ Loaded {len(self.plugins)} grader plugins")
        for plugin in self.plugins.values():
            print(f"   - {plugin}")
    
    def _load_grader(self, filepath: Path):
        """Load a single grader module"""
        module_name = filepath.stem
        
        try:
            # Import the module
            spec = importlib.util.spec_from_file_location(module_name, filepath)
            if not spec or not spec.loader:
                print(f"⚠️  Could not load {module_name}")
                return
            
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            # Find the grade() function
            if not hasattr(module, 'grade'):
                print(f"⚠️  {module_name} missing grade() function")
                return
            
            grade_func = getattr(module, 'grade')
            
            # Validate signature
            sig = inspect.signature(grade_func)
            params = list(sig.parameters.keys())
            
            if len(params) < 1:
                print(f"⚠️  {module_name}.grade() must accept (files, context) parameters")
                return
            
            # Extract challenge name from filename: grade_p1.py → p1
            challenge_name = module_name.replace('grade_', '')
            
            # Create plugin
            plugin = GraderPlugin(
                name=challenge_name,
                module_path=filepath,
                grade_func=grade_func
            )
            
            self.plugins[challenge_name] = plugin
            
        except Exception as e:
            print(f"❌ Failed to load {module_name}: {e}")
    
    def get_grader(self, challenge: str) -> GraderPlugin:
        """Get grader plugin for a challenge"""
        return self.plugins.get(challenge)
    
    def list_graders(self) -> List[str]:
        """List available graders"""
        return list(self.plugins.keys())
    
    def grade_submission(self, challenge: str, filepath: str, team_id: int, contest_id: int = 1) -> Dict:
        """Grade a submission using the appropriate plugin"""
        plugin = self.get_grader(challenge)
        
        if not plugin:
            return {
                'score': 0,
                'max_score': 200,
                'details': {
                    'error': f'No grader found for challenge: {challenge}',
                    'available_graders': self.list_graders()
                }
            }
        
        # Prepare inputs
        files = {'main': filepath}
        context = {
            'team_id': team_id,
            'challenge': challenge,
            'contest_id': contest_id
        }
        
        # Execute grader
        return plugin.grade(files, context)
    
    def reload_graders(self):
        """Hot-reload all graders (useful for development)"""
        print("🔄 Reloading graders...")
        self.plugins.clear()
        
        # Clear module cache for grader modules
        to_remove = [name for name in sys.modules if name.startswith('grade_')]
        for name in to_remove:
            del sys.modules[name]
        
        self.discover()


# Global registry (initialized by app)
grader_registry: GraderRegistry = None


def init_graders(graders_dir: Path):
    """Initialize grader plugin system"""
    global grader_registry
    grader_registry = GraderRegistry(graders_dir)
    return grader_registry


def get_grader(challenge: str) -> GraderPlugin:
    """Get grader for a challenge"""
    if not grader_registry:
        raise RuntimeError("Grader registry not initialized")
    return grader_registry.get_grader(challenge)


def grade_submission(challenge: str, filepath: str, team_id: int, contest_id: int = 1) -> Dict:
    """Grade a submission (convenience function)"""
    if not grader_registry:
        raise RuntimeError("Grader registry not initialized")
    return grader_registry.grade_submission(challenge, filepath, team_id, contest_id)

