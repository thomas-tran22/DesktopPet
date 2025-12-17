import sys
from PyQt6.QtWidgets import QApplication, QWidget, QLabel
from PyQt6.QtCore import Qt, QTimer, QPoint
from PyQt6.QtGui import QPixmap, QTransform
import json
from enum import Enum
import time
import random


class State(Enum):
    Idle = 1
    Idle2 = 2
    Attack = 3
    Movement = 4
    Damage = 5
    Death = 6
    Sleep = 7







class Animation:
    def __init__(self, name, frames, fps=10, loop=True):
        self.name = name
        self.frames = frames
        self.fps = fps
        self.loop = loop
        self.frame_duration = 1.0 / fps
        
        self.current_frame_index = 0
        self.time_accumulator = 0.0
        self.finished = False
    
    def update(self, delta_time):
        if self.finished and not self.loop:
            return
        
        self.time_accumulator += delta_time
        
        while self.time_accumulator >= self.frame_duration:
            self.time_accumulator -= self.frame_duration
            self.current_frame_index += 1
            
            if self.current_frame_index >= len(self.frames):
                if self.loop:
                    self.current_frame_index = 0
                else:
                    self.current_frame_index = len(self.frames) - 1
                    self.finished = True
    
    def get_current_frame(self):
        return self.frames[self.current_frame_index]
    
    def reset(self):
        self.current_frame_index = 0
        self.time_accumulator = 0.0
        self.finished = False


class AnimationManager:
    def __init__(self, pet_name, frames_data):
        self.pet_name = pet_name
        self.frames_data = frames_data
        self.animations = {}
        self._load_animations()
        self.current_animation = None
    
    def _load_animations(self):
        state_frames = {}
        
        for frame_key, frame_data in self.frames_data.items():
            if "(" in frame_key and ")" in frame_key:
                state_name = frame_key.split("(")[1].split(")")[0]
                
                if state_name not in state_frames:
                    state_frames[state_name] = []
                
                state_frames[state_name].append((frame_key, frame_data))
        
        animation_settings = {
            "Idle": {"fps": 8, "loop": True},
            "Idle2": {"fps": 10, "loop": True},
            "Attack": {"fps": 15, "loop": False},
            "Movement": {"fps": 12, "loop": True},
            "Damage": {"fps": 20, "loop": False},
            "Death": {"fps": 10, "loop": False},
            "Sleep": {"fps": 6, "loop": True},
        }
        
        for state_name, frame_list in state_frames.items():
            frame_list.sort(key=lambda x: self._extract_frame_number(x[0]))
            frames = [frame_data for _, frame_data in frame_list]
            
            settings = animation_settings.get(state_name, {"fps": 10, "loop": True})
            
            self.animations[state_name] = Animation(
                state_name,
                frames,
                fps=settings["fps"],
                loop=settings["loop"]
            )
    
    def _extract_frame_number(self, frame_key):
        try:
            parts = frame_key.split()
            number_with_ext = parts[-1]
            number_str = number_with_ext.split(".")[0]
            return int(number_str)
        except (ValueError, IndexError):
            return 0
    
    def set_animation(self, state_name):
        if state_name in self.animations:
            if self.current_animation != self.animations[state_name]:
                self.current_animation = self.animations[state_name]
                self.current_animation.reset()
    
    def update(self, delta_time):
        if self.current_animation:
            self.current_animation.update(delta_time)
    
    def get_current_frame(self):
        if self.current_animation:
            return self.current_animation.get_current_frame()
        return None
    


class StateMachine:
    current_state: State
    anim_manager : AnimationManager

    state_delays = {State.Idle: 3, State.Idle2: 3, State.Movement: 6, State.Sleep: 15}

    def __init__(self, initial_state: State, anim_manager: AnimationManager):
        self.anim_manager = anim_manager
        self.set_state(initial_state)
        self.refresh_time = self.state_delays[self.current_state]

    def reroll_state(self):
        print("reroll")
        randVal = random.randint(1,100)
        if(randVal <= 15):
           self.set_state(State.Sleep)
           return
        if(randVal <= 70):
            self.set_state(State.Movement)
            return
        if(randVal <= 85):
            self.set_state(State.Idle)
            return
        if(randVal <= 100):
            self.set_state(State.Idle2)
            return
        
        

    def set_state(self,new_state: State):
        self.current_state = new_state
        self.anim_manager.set_animation(new_state.name)
        self.refresh_time = self.state_delays[self.current_state]
    

    def set_state_from_string(self, new_state: str):
        try:
            state_enum = State[new_state]  # Get enum by name
            self.set_state(state_enum)
        except KeyError:
            print(f"Invalid state: {new_state}")

        



#ToDO figure out the size discrepenc
class PetWidget(QWidget):
    """
    A self-contained pet widget that can be used as a child widget.
    No window flags, no setMask(), just renders the sprite.
    """

    speed : int = 200
    def __init__(self, pet_name, size=64, parent=None):
        super().__init__(parent)
        
        # No window flags - this is a normal widget
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        # Load sprite sheet
        self.pet_name = pet_name
        self.sprite_sheet = QPixmap(f"Assets/{pet_name} Sprite Sheet.png")
        frames_data = json.load(open(f"Assets/{pet_name} Sprite Sheet.json"))["frames"]

        self.velocity = QPoint(0, 0)
        
        # Animation manager (each pet has its own)
        self.anim_manager = AnimationManager(pet_name, frames_data)
        self.state_machine = StateMachine(State.Idle,self.anim_manager)



        
        # Display label
        self.label = QLabel(self)
        self.label.setGeometry(0, 0, size, int(size / 2))
        
        # State
        self.size = size
        self.facing_left = False
        
        # Timing
        self.last_update_time = time.time()
        
        # Widget size
        self.resize(size, size)
        
        # Timer for animation
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_tick)
        self.timer.start(16)
        
        # Dragging (if you want draggable pets within the container)
        self.dragging = False
        self.drag_offset = QPoint()
    
    def update_tick(self):
        current_time = time.time()
        #create delta time
        delta_time = current_time - self.last_update_time
        self.last_update_time = current_time
        self.state_machine.refresh_time -= delta_time

        #update state machine 
        if(self.state_machine.refresh_time < 0):
            self.state_machine.reroll_state()
            if(self.state_machine.current_state == State.Movement):
                self.set_random_direction()
        #update velocity
        if self.state_machine.current_state == State.Movement:
            self.update_movement(delta_time)
        else:
            self.velocity = QPoint(0, 0)
        self.anim_manager.update(delta_time)
        self.render_frame()


    def update_movement(self, delta_time):
        """Handle movement when in Movement state"""
        # Move the pet
        if self.parent():
            # Calculate new position
            new_x = self.x() + int(self.velocity.x() * delta_time)
            new_y = self.y() + int(self.velocity.y() * delta_time)


            
            # Bounce off walls
            if new_x <= 0 or new_x >= self.parent().width() - self.width():
                self.velocity.setX(-self.velocity.x())  # Reverse X direction
                new_x = max(0, min(new_x, self.parent().width() - self.width()))
                self.flip_direction()
                 
            
            if new_y <= 0 or new_y >= self.parent().height() - self.height():
                self.velocity.setY(-self.velocity.y())  # Reverse Y direction
                new_y = max(0, min(new_y, self.parent().height() - self.height()))
            
            self.move(new_x, new_y)

    def set_random_direction(self):
        """Set a random direction (8 directions)"""
        directions = [
            (1, 0),   # Right
            (1, 1),   # Down-Right
            (0, 1),   # Down
            (-1, 1),  # Down-Left
            (-1, 0),  # Left
            (-1, -1), # Up-Left
            (0, -1),  # Up
            (1, -1),  # Up-Right
        ]
        
        dx, dy = random.choice(directions)
        
        # Normalize diagonal movement so speed is consistent
        import math
        magnitude = math.sqrt(dx*dx + dy*dy)
        if magnitude > 0:
            dx = dx / magnitude
            dy = dy / magnitude
        
        self.velocity = QPoint(int(dx * self.speed), int(dy * self.speed))
        
        # Update facing direction
        if dx < 0:
            self.facing_left = True
        elif dx > 0:
            self.facing_left = False
    
    def render_frame(self):
        frame_data = self.anim_manager.get_current_frame()
        if not frame_data:
            return
        
        frame_info = frame_data["frame"]
        frame_pixmap = self.sprite_sheet.copy(
            frame_info["x"],
            frame_info["y"],
            frame_info["w"],
            frame_info["h"]
        )
        
        # Scale to widget size
        scaled = frame_pixmap.scaled(
            self.size, self.size,
            Qt.AspectRatioMode.KeepAspectRatio,
        )
        
        # Flip if needed
        if self.facing_left:
            transform = QTransform().scale(-1, 1)
            scaled = scaled.transformed(transform)
        
        # Just set the pixmap - NO setMask() since we're a child widget
        self.label.setPixmap(scaled)
 
    
    def flip_direction(self):
        self.facing_left = not self.facing_left



    #movement logic
        
    #def handle_boarder():


    def face_left(self,faceLeft: bool):
        if(faceLeft):
            self.facing_left = True
        else:
            self.face_left = False

    # Optional: Make pets draggable within the parent window
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging = True
            self.drag_offset = event.pos()

        



    def set_state(self, new_state: str):
        self.state_machine.set_state_from_string(new_state)
        if(self.state_machine.current_state == State.Movement):
                self.set_random_direction()
    
    def mouseMoveEvent(self, event):
        if self.dragging:
            # Move within parent widget
            new_pos = self.mapToParent(event.pos() - self.drag_offset)
            
            # Keep within parent bounds
            if self.parent():
                new_pos.setX(max(0, min(new_pos.x(), self.parent().width() - self.width())))
                new_pos.setY(max(0, min(new_pos.y(), self.parent().height() - self.height())))
            
            self.move(new_pos)
    
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging = False


class OBSPreviewWindow(QWidget):
    """
    Container window for multiple pets.
    Transparent background, capturable by OBS.
    """
    def __init__(self, width=800, height=600):
        super().__init__()
        
        # Regular window with transparency
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnBottomHint |
            Qt.WindowType.Window |
            Qt.WindowType.NoDropShadowWindowHint
        )

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        # Size
        self.resize(width, height)
        self.setWindowTitle("ObsPets")
        screen = QApplication.primaryScreen().geometry()
        screen_width = screen.width()
        self.resize(screen_width, 250)

        # List to track all pet widgets
        self.pets = []
    
    def add_pet(self, pet_name, x=-1, y=-1, size=128):
        """Add a new pet to the window"""
        pet = PetWidget(pet_name, size=size, parent=self)
        if(x < 0 or x >= self.width()):
            print(self.width())
            x = random.randint(0,int(self.width()) - size)
        if(y < 0 or y >= int(self.height() - 1 )):
            print(self.height())

            y = random.randint(0,int(self.height()) - size)
        print(f"({x},{y})")
        pet.move(x, y)
        pet.show()
        
        self.pets.append(pet)
        return pet
    
    def remove_pet(self, pet):
        """Remove a pet from the window"""
        if pet in self.pets:
            self.pets.remove(pet)
            pet.deleteLater()
    
    def clear_pets(self):
        """Remove all pets"""
        for pet in self.pets:
            pet.deleteLater()
        self.pets.clear()


class DesktopPet(QWidget):
    """
    Desktop pet version - stays on top, transparent, draggable.
    Uses PetWidget internally.
    """
    def __init__(self, pet_name):
        super().__init__()
        
        # Desktop pet window flags
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool |
            Qt.WindowType.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # Create the pet widget as a child
        self.pet_widget = PetWidget(pet_name, size=64, parent=self)
        self.pet_widget.move(0, 0)
        
        # Size matches pet
        self.resize(64, 64)
        
        # Dragging for the whole window
        self.dragging = False
        self.drag_offset = QPoint()
        
        # Update mask based on pet sprite
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_mask)
        self.timer.start(16)
    
    def update_mask(self):
        """Update window mask to match sprite shape"""
        if self.pet_widget.label.pixmap():
            self.setMask(self.pet_widget.label.pixmap().mask())
    
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging = True
            self.drag_offset = event.globalPosition().toPoint() - self.pos()
    
    def mouseMoveEvent(self, event):
        if self.dragging:
            self.move(event.globalPosition().toPoint() - self.drag_offset)
    
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging = False


if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Option 1: OBS Preview with multiple pets
    obs_window = OBSPreviewWindow(800, 600)
    
    # Add multiple pets at different positions
    pet1 = obs_window.add_pet("Red Panda")
    pet2 = obs_window.add_pet("Red Panda")
    pet3 = obs_window.add_pet("Red Panda")
    
    # You can control them individually
    pet1.set_state("Movement")
    pet2.set_state("Idle2")
    pet3.set_state("Sleep")
    
    pet2.flip_direction()  # Make one face left
    
    obs_window.show()
    
    sys.exit(app.exec())

