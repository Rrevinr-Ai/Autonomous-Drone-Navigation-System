"""
Path Planning System
Implements A*, D*, RRT algorithms with adaptive re-routing
"""

import logging
from typing import List, Optional
from core.data_types import Position, Waypoint, Path

logger = logging.getLogger(__name__)


class PathPlanner:
    """Main path planning system"""
    
    def __init__(self, config: dict):
        """
        Initialize path planner
        
        Args:
            config: Path planning configuration
        """
        self.config = config
        self.algorithm = config.get('algorithm', 'a_star')  # 'a_star', 'd_star', 'rrt', 'rrt_star'
        self.replan_enabled = config.get('replan_enabled', True)
        self.replan_threshold = config.get('replan_threshold', 5.0)  # meters
        
        # Initialize algorithm
        if self.algorithm == 'a_star':
            from path_planning.a_star import AStarPlanner
            self.planner = AStarPlanner(config.get('a_star', {}))
        elif self.algorithm == 'd_star':
            from path_planning.d_star import DStarPlanner
            self.planner = DStarPlanner(config.get('d_star', {}))
        elif self.algorithm in ['rrt', 'rrt_star']:
            from path_planning.rrt import RRTPlanner
            self.planner = RRTPlanner(config.get('rrt', {}))
        else:
            raise ValueError(f"Unknown algorithm: {self.algorithm}")
        
        self.current_path = None
    
    def plan_path(self, start: Position, goal: Position, obstacles: List = None) -> Optional[Path]:
        """
        Plan path from start to goal
        
        Args:
            start: Start position
            goal: Goal position
            obstacles: List of obstacles to avoid
            
        Returns:
            Planned path or None if no path found
        """
        path = self.planner.plan(start, goal, obstacles or [])
        self.current_path = path
        return path
    
    def replan_path(self, current_pos: Position, obstacles: List = None) -> Optional[Path]:
        """
        Replan path from current position
        
        Args:
            current_pos: Current position
            obstacles: Updated obstacle list
            
        Returns:
            Replanned path or None
        """
        if self.current_path is None or not self.replan_enabled:
            return None
        
        # Get remaining goal
        if self.current_path.waypoints:
            goal = self.current_path.waypoints[-1].position
            return self.plan_path(current_pos, goal, obstacles)
        
        return None
    
    def update(self):
        """Update path planner"""
        pass
    
    def shutdown(self):
        """Shutdown path planner"""
        logger.info("Path Planner shut down")

