import sys
from PyQt6.QtWidgets import QApplication, QWidget, QLabel
from PyQt6.QtCore import Qt, QTimer, QPoint
from PyQt6.QtGui import QPixmap, QTransform
import json
from enum import Enum
import time


class State(Enum):
    Idle = 1
    Idle2 = 2
    Attack = 3
    Movement = 4
    Damage = 5
    Death = 6
    Sleep = 7


class Animation:
    """Represents a single animation with its own timing"""
    def __init__(self, name, frames, fps=10, loop=True):
        self.name = name
        self.frames = frames  # List of frame data dicts
        self.fps = fps
        self.loop = loop
        self.frame_duration = 1.0 / fps  # Duration of each frame in seconds
        
        self.current_frame_index = 0
        self.time_accumulator = 0.0
        self.finished = False
    
    def update(self, delta_time):
        """Update animation with delta time in seconds"""
        if self.finished and not self.loop:
            return
        
        self.time_accumulator += delta_time
        
        # Check if we need to advance to next frame
        while self.time_accumulator >= self.frame_duration:
            self.time_accumulator -= self.frame_duration
            self.current_frame_index += 1
            
            # Handle loop/end
            if self.current_frame_index >= len(self.frames):
                if self.loop:
                    self.current_frame_index = 0
                else:
                    self.current_frame_index = len(self.frames) - 1
                    self.finished = True
    
    def get_current_frame(self):
        """Returns the current frame data"""
        return self.frames[self.current_frame_index]
    
    def reset(self):
        """Reset animation to beginning"""
        self.current_frame_index = 0
        self.time_accumulator = 0.0
        self.finished = False


class AnimationManager:
    """Manages all animations for the pet"""
    def __init__(self, pet_name, frames_data):
        self.pet_name = pet_name
        self.frames_data = frames_data
        self.animations = {}
        
        # Load all animations from the sprite sheet data
        self._load_animations()
        
        self.current_animation = None
    
    def _load_animations(self):
        """Parse the frames data and create Animation objects for each state"""
        # Group frames by state
        state_frames = {}
        
        for frame_key, frame_data in self.frames_data.items():
            # Parse the frame key: "Red Panda Sprite Sheet (StateName) X.ase"
            if "(" in frame_key and ")" in frame_key:
                state_name = frame_key.split("(")[1].split(")")[0]
                
                if state_name not in state_frames:
                    state_frames[state_name] = []
                
                state_frames[state_name].append(frame_data)
        
        # Create Animation objects for each state
        # You can customize FPS per animation here
        animation_settings = {
            "Idle": {"fps": 8, "loop": True},
            "Idle2": {"fps": 10, "loop": True},
            "Attack": {"fps": 15, "loop": False},  # Fast, non-looping
            "Movement": {"fps": 12, "loop": True},
            "Damage": {"fps": 20, "loop": False},
            "Death": {"fps": 10, "loop": False},
            "Sleep": {"fps": 6, "loop": True},  # Slow, peaceful
        }
        
        for state_name, frames in state_frames.items():
            # Sort frames by their index in the filename
            frames.sort(key=lambda x: self._extract_frame_number(x))
            
            settings = animation_settings.get(state_name, {"fps": 10, "loop": True})
            
            self.animations[state_name] = Animation(
                state_name,
                frames,
                fps=settings["fps"],
                loop=settings["loop"]
            )
    
    def _extract_frame_number(self, frame_data):
        """Extract frame number from frame data for sorting"""
        # This is a helper to ensure frames are in correct order
        # You might need to adjust based on your JSON structure
        return 0  # Placeholder - adjust based on your data
    
    def set_animation(self, state_name):
        """Change to a different animation"""
        if state_name in self.animations:
            if self.current_animation != self.animations[state_name]:
                self.current_animation = self.animations[state_name]
                self.current_animation.reset()
        else:
            print(f"Warning: Animation '{state_name}' not found")
    
    def update(self, delta_time):
        """Update current animation"""
        if self.current_animation:
            self.current_animation.update(delta_time)
    
    def get_current_frame(self):
        """Get current frame data"""
        if self.current_animation:
            return self.current_animation.get_current_frame()
        return None


class Pet(QWidget):
    def __init__(self, pet_name):
        super().__init__()
        
        # Window setup
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool |
            Qt.WindowType.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # Load sprite sheet
        self.pet_name = pet_name
        self.sprite_sheet = QPixmap(f"Assets/{pet_name} Sprite Sheet.png")
        frames_data = json.load(open(f"Assets/{pet_name} Sprite Sheet.json"))["frames"]
        
        # Animation manager
        self.anim_manager = AnimationManager(pet_name, frames_data)
        self.anim_manager.set_animation("Idle")  # Start with an animation
        
        # Display
        self.label = QLabel(self)
        self.label.setGeometry(0, 0, 64, 64)
        self.resize(64, 64)
        
        # State
        self.facing_left = False
        
        # Dragging
        self.drag_offset = QPoint()
        self.dragging = False
        
        # Timing
        self.last_update_time = time.time()
        
        # Update timer - runs at consistent rate (e.g., 60 FPS)
        # But animations can run at their own speeds
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_tick)
        self.timer.start(16)  # ~60 FPS game loop
        
    def update_tick(self):
        """Main update loop - runs at fixed rate"""
        current_time = time.time()
        delta_time = current_time - self.last_update_time
        self.last_update_time = current_time
        
        # Update animation with delta time
        self.anim_manager.update(delta_time)
        
        # Render current frame
        self.render_frame()
        
        # Game logic updates would go here
        # e.g., movement, state changes, AI decisions
    
    def render_frame(self):
        """Render the current animation frame"""
        frame_data = self.anim_manager.get_current_frame()
        
        if not frame_data:
            return
        
        # Extract frame from sprite sheet
        frame_info = frame_data["frame"]
        frame_pixmap = self.sprite_sheet.copy(
            frame_info["x"],
            frame_info["y"],
            frame_info["w"],
            frame_info["h"]
        )
        
        # Scale
        scaled = frame_pixmap.scaled(
            64, 64,
            Qt.AspectRatioMode.KeepAspectRatio,
        )
        
        # Flip if needed
        if self.facing_left:
            transform = QTransform().scale(-1, 1)
            scaled = scaled.transformed(transform)
        
        # Update mask and display
        if not scaled.isNull():
            self.setMask(scaled.mask())
        
        self.label.setPixmap(scaled)
    
    def change_animation(self, state_name):
        """Change to a different animation"""
        self.anim_manager.set_animation(state_name)
    
    def flip_direction(self):
        """Flip horizontal direction"""
        self.facing_left = not self.facing_left
    
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging = True
            self.drag_offset = event.globalPosition().toPoint() - self.pos()
            
            # Debug: cycle through animations on click
            states = ["Idle", "Idle2", "Attack", "Movement", "Sleep"]
            current = self.anim_manager.current_animation.name if self.anim_manager.current_animation else "Idle"
            try:
                next_idx = (states.index(current) + 1) % len(states)
                self.change_animation(states[next_idx])
                print(f"Changed to: {states[next_idx]}")
            except ValueError:
                self.change_animation("Idle")

    def mouseMoveEvent(self, event):
        if self.dragging:
            self.move(event.globalPosition().toPoint() - self.drag_offset)
            
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging = False


if __name__ == "__main__":
    app = QApplication(sys.argv)
    # pet = Pet("Red Panda")
    # pet.show()
    ferret = Pet("Ferret")
    ferret.show()
    sys.exit(app.exec())
