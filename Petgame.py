import pygame
import json
from enum import Enum

class DesktopPet:
    def __init__(self):
        pygame.init()
        
        # Borderless window with transparency
        self.screen = pygame.display.set_mode((64, 64), pygame.NOFRAME)
        pygame.display.set_caption("Desktop Pet")
        
        # Set transparency color key
        self.sprite_sheet = pygame.image.load("Assets/Red Panda Sprite Sheet.png").convert_alpha()
        
        self.clock = pygame.time.Clock()
        self.frame = 0
        
    def run(self):
        running = True
        dragging = False
        
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    dragging = True
                elif event.type == pygame.MOUSEBUTTONUP:
                    dragging = False
                elif event.type == pygame.MOUSEMOTION and dragging:
                    # Move window
                    pass
            
            # Clear screen with transparency
            self.screen.fill((0, 0, 0, 0))
            
            # Draw current frame
            frame_rect = self.get_frame_rect()
            self.screen.blit(self.sprite_sheet, (0, 0), frame_rect)
            
            pygame.display.flip()
            self.clock.tick(10)  # 10 FPS



if __name__ == "__main__":
    app = DesktopPet()
    while(True):
        app.run()
# Pygame has better transparency handling than PyQt