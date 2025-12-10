import tkinter as tk
import random

class SnakeGame:
    def __init__(self, master, on_game_over):
        self.master = master
        self.on_game_over = on_game_over
        self.master.title("Snake Game")
        self.master.geometry("400x400")
        self.master.resizable(False, False)

        self.GAME_WIDTH = 400
        self.GAME_HEIGHT = 400
        self.SPEED = 100
        self.SPACE_SIZE = 20
        self.BODY_PARTS = 3
        self.SNAKE_COLOR = "#00FF00"
        self.FOOD_COLOR = "#FF0000"
        self.BG_COLOR = "#000000"

        self.score = 0
        self.direction = 'down'

        self.label = tk.Label(master, text="Score: {}".format(self.score), font=('consolas', 20))
        self.label.pack()

        self.canvas = tk.Canvas(master, bg=self.BG_COLOR, 
                                height=self.GAME_HEIGHT, 
                                width=self.GAME_WIDTH,
                                highlightthickness=0) 
        self.canvas.pack()

        self.master.bind('<Left>', lambda event: self.change_direction('left'))
        self.master.bind('<Right>', lambda event: self.change_direction('right'))
        self.master.bind('<Up>', lambda event: self.change_direction('up'))
        self.master.bind('<Down>', lambda event: self.change_direction('down'))

        self.snake = [[0, 0]] * self.BODY_PARTS
        self.food = [0, 0]
        self.place_food()

        self.next_turn()

    def place_food(self):
        cols = (self.GAME_WIDTH // self.SPACE_SIZE) - 2
        rows = (self.GAME_HEIGHT // self.SPACE_SIZE) - 2
        
        # Ensure we don't crash if grid is too small
        if cols < 1: cols = 1
        if rows < 1: rows = 1

        x = random.randint(1, cols) * self.SPACE_SIZE
        y = random.randint(1, rows) * self.SPACE_SIZE
        
        self.food = [x, y]

    def next_turn(self):
        x, y = self.snake[0]

        if self.direction == 'up':
            y -= self.SPACE_SIZE
        elif self.direction == 'down':
            y += self.SPACE_SIZE
        elif self.direction == 'left':
            x -= self.SPACE_SIZE
        elif self.direction == 'right':
            x += self.SPACE_SIZE

        self.snake.insert(0, [x, y])

        if x == self.food[0] and y == self.food[1]:
            self.score += 1
            self.label.config(text="Score: {}".format(self.score))
            self.place_food()
        else:
            del self.snake[-1]

        if self.check_collisions():
            self.game_over()
        else:
            self.draw_elements()
            self.master.after(self.SPEED, self.next_turn)

    def draw_elements(self):
        self.canvas.delete("all")
        # Draw Food
        self.canvas.create_oval(self.food[0], self.food[1], self.food[0] + self.SPACE_SIZE, self.food[1] + self.SPACE_SIZE, fill=self.FOOD_COLOR, tag="food")
        # Draw Snake
        for x, y in self.snake:
            self.canvas.create_rectangle(x, y, x + self.SPACE_SIZE, y + self.SPACE_SIZE, fill=self.SNAKE_COLOR, tag="snake")

    def change_direction(self, new_direction):
        if new_direction == 'left' and self.direction != 'right':
            self.direction = new_direction
        elif new_direction == 'right' and self.direction != 'left':
            self.direction = new_direction
        elif new_direction == 'up' and self.direction != 'down':
            self.direction = new_direction
        elif new_direction == 'down' and self.direction != 'up':
            self.direction = new_direction

    def check_collisions(self):
        x, y = self.snake[0]
        if x < 0 or x >= self.GAME_WIDTH or y < 0 or y >= self.GAME_HEIGHT:
            return True
        for body_part in self.snake[1:]:
            if x == body_part[0] and y == body_part[1]:
                return True
        return False

    def game_over(self):
        self.canvas.delete("all")
        self.canvas.create_text(self.canvas.winfo_width()/2, self.canvas.winfo_height()/2,
                               font=('consolas', 50), text="GAME OVER", fill="red", tag="gameover")
        # Send score back to main GUI after 1 second
        self.master.after(1000, lambda: self.close_and_send())

    def close_and_send(self):
        self.on_game_over(self.score)
        self.master.destroy()