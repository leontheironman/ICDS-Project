import urllib.request
import io
from PIL import Image as PILImage, ImageTk
import threading
import select
from tkinter import *
from tkinter import font
from tkinter import ttk
from chat_utils import *
import json
import snake

class GUI:
    # constructor method
    def __init__(self, send, recv, sm, s):
        # chat window which is currently hidden
        self.Window = Tk()
        self.Window.withdraw()
        self.send = send
        self.recv = recv
        self.sm = sm
        self.socket = s
        self.my_msg = ""
        self.system_msg = ""

    def login(self):
            # login window
            self.login = Toplevel()
            # set the title
            self.login.title("Login")
            self.login.resizable(width=False, height=False)
            
            # 1. MAKE WINDOW TALLER (Changed 300 -> 400 to fit image)
            self.login.configure(width=400, height=400)

            # 2. ADD THE IMAGE
            try:
                # Load the original image
                self.original_img = PhotoImage(file="logo.png")
                
                # RESIZE HERE: 
                # subsample(2, 2) makes it 1/2 size
                # subsample(3, 3) makes it 1/3 size, etc.
                self.img = self.original_img.subsample(26, 26) 
                
                self.logo_lbl = Label(self.login, image=self.img)
                self.logo_lbl.place(relx=0.5, rely=0.15, anchor=CENTER)
                
            except Exception as e:
                print("Image error:", e)
                # If image fails, we just continue without it

            # 3. SHIFT EVERYTHING DOWN (Adjusted rely values)
            self.pls = Label(self.login, 
                        text="Please login to continue",
                        justify=CENTER, 
                        font="Helvetica 14 bold")
            
            # Moved down to 0.35
            self.pls.place(relheight=0.15, relx=0.2, rely=0.30) 

            # --- USERNAME ---
            self.labelName = Label(self.login, text="Name: ", font="Helvetica 12")
            # Moved down to 0.45
            self.labelName.place(relheight=0.2, relx=0.1, rely=0.45) 

            self.entryName = Entry(self.login, font="Helvetica 14")
            self.entryName.place(relwidth=0.4, relheight=0.1, relx=0.35, rely=0.50)
            self.entryName.focus()

            # --- PASSWORD ---
            self.labelPass = Label(self.login, text="Password: ", font="Helvetica 12")
            # Moved down to 0.60
            self.labelPass.place(relheight=0.2, relx=0.1, rely=0.60) 

            self.entryPass = Entry(self.login, font="Helvetica 14", show="*")
            self.entryPass.place(relwidth=0.4, relheight=0.1, relx=0.35, rely=0.65)

            # --- BUTTON ---
            self.go = Button(self.login,
                            text="CONTINUE", 
                            font="Helvetica 14 bold", 
                            command=lambda: self.goAhead(self.entryName.get()))
            
            # Moved down to 0.80
            self.go.place(relx=0.4, rely=0.80)
            
            self.login.protocol("WM_DELETE_WINDOW", self.on_close_login)

    def on_close_login(self):
        # When login window is closed, destroy main root too
        self.login.destroy()
        self.Window.destroy()
        import sys; sys.exit(0)

    def goAhead(self, name):
        # Grab password
        password = self.entryPass.get()
        if len(name) > 0:
            # Send name AND password
            msg = json.dumps({"action": "login", "name": name, "password": password})
            self.send(msg)
            response = json.loads(self.recv())
            
            if response["status"] == 'ok':
                self.login.destroy()
                self.sm.set_state(S_LOGGEDIN)
                self.sm.set_myname(name)
                self.layout(name)
                self.textCons.config(state=NORMAL)
                self.textCons.insert(END, "Welcome " + name + "\n")
                self.textCons.config(state=DISABLED)
                # start the thread to receive messages
                recv_thread = threading.Thread(target=self.proc)
                recv_thread.daemon = True
                recv_thread.start()
            elif response["status"] == 'wrong_pass':
                self.labelName.config(text="Wrong Password!", fg="red")
            elif response["status"] == 'duplicate':
                self.labelName.config(text="User already logged in", fg="red")

    # The main layout of the chat
    def layout(self, name):
        self.name = name
        # to show chat window
        self.Window.deiconify()
        self.Window.title("CHATROOM")
        self.Window.resizable(width = False,
                              height = False)
        self.Window.configure(width = 470,
                              height = 550,
                              bg = "#17202A")
        self.labelHead = Label(self.Window,
                             bg = "#17202A", 
                             fg = "#EAECEE",
                             text = self.name,
                             font = "Helvetica 13 bold",
                             pady = 5)
          
        self.labelHead.place(relwidth = 1)
        self.line = Label(self.Window,
                          width = 450,
                          bg = "#ABB2B9")
          
        self.line.place(relwidth = 1,
                        rely = 0.07,
                        relheight = 0.012)
          
        self.textCons = Text(self.Window,
                             width = 20, 
                             height = 2,
                             bg = "#17202A",
                             fg = "#EAECEE",
                             font = "Helvetica 14", 
                             padx = 5,
                             pady = 5)
          
        self.textCons.place(relheight = 0.745,
                            relwidth = 1, 
                            rely = 0.08)
          
        self.labelBottom = Label(self.Window,
                                 bg = "#ABB2B9",
                                 height = 80)
          
        self.labelBottom.place(relwidth = 1,
                               rely = 0.825)
          
        self.entryMsg = Entry(self.labelBottom,
                              bg = "#2C3E50",
                              fg = "#EAECEE",
                              font = "Helvetica 13")
          
        self.entryMsg.place(relwidth = 0.74,
                            relheight = 0.06,
                            rely = 0.008,
                            relx = 0.011)
          
        self.entryMsg.focus()
          
        # create a Send Button
        self.buttonMsg = Button(self.labelBottom,
                                text="Send",
                                font="Helvetica 10 bold", 
                                width=20,
                                bg="#ABB2B9",
                                command=lambda: self.sendButton(self.entryMsg.get()))
        
        self.buttonGame = Button(self.labelBottom,
                                text="GAME",
                                font="Helvetica 10 bold",
                                width=10,
                                bg="#ABB2B9",
                                command=self.open_game)
        self.buttonGame.place(relx=0.55, rely=0.008, relheight=0.06, relwidth=0.20)
          
        # Moved to the right to make room
        self.buttonMsg.place(relx=0.77, rely=0.008, relheight=0.06, relwidth=0.22)
          
        self.textCons.config(cursor = "arrow")
          
        # create a scroll bar
        scrollbar = Scrollbar(self.textCons)
        scrollbar.place(relheight = 1,
                        relx = 0.974)
        scrollbar.config(command = self.textCons.yview)
        self.textCons.config(state = DISABLED)

    def sendButton(self, msg):
        self.textCons.config(state = DISABLED)
        self.my_msg = msg
        self.entryMsg.delete(0, END)

    def proc(self):
        while True:
            read, write, error = select.select([self.socket], [], [], 0)
            peer_msg = []
            if self.socket in read:
                peer_msg = self.recv()
            
            if len(self.my_msg) > 0 or len(peer_msg) > 0:
                # Get the message from the state machine
                # .strip() removes all leading/trailing whitespace & newlines
                new_text = self.sm.proc(self.my_msg, peer_msg).strip()
                
                self.my_msg = ""
                
                # Only print if there is actual text
                if len(new_text) > 0:
                    
                    # --- IMAGE HANDLING ---
                    if "[IMAGE]:" in new_text:
                        parts = new_text.split("[IMAGE]:")
                        username_text = parts[0].strip()
                        url = parts[1].strip()
                        
                        self.textCons.config(state=NORMAL)
                        
                        # 1. Insert Username
                        self.textCons.insert(END, username_text + "\n")
                        
                        # 2. Insert Image
                        self.display_image(url)
                        
                        # 3. Standard Spacing after image
                        self.textCons.insert(END, "\n\n") 
                        self.textCons.config(state=DISABLED)
                        self.textCons.see(END)
                    
                    # --- TEXT HANDLING ---
                    else:
                        self.textCons.config(state=NORMAL)
                        
                        # 1. Insert the clean text
                        self.textCons.insert(END, new_text)
                        
                        # 2. Force exactly ONE blank line between messages
                        self.textCons.insert(END, "\n\n")
                        
                        self.textCons.config(state=DISABLED)
                        self.textCons.see(END)
                
                self.system_msg = ""

    def display_image(self, url):
        try:
            print(f"Attempting to download: {url}")
            
            # 1. Create a request with a "User-Agent" header
            # This makes the server think we are a Chrome browser, not a Python script
            req = urllib.request.Request(
                url, 
                headers={'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.114 Safari/537.36'}
            )
            
            # 2. Download the data with a timeout (so it doesn't freeze forever)
            with urllib.request.urlopen(req, timeout=10) as response:
                raw_data = response.read()
            
            # 3. Process the image
            image = PILImage.open(io.BytesIO(raw_data))
            image.thumbnail((300, 300)) # Resize
            
            tk_image = ImageTk.PhotoImage(image)
            
            # 4. Store and Display
            if not hasattr(self, "images"):
                self.images = []
            self.images.append(tk_image)
            
            self.textCons.image_create(END, image=tk_image)
            print("Image displayed successfully.")
            
        except Exception as e:
            # THIS PRINT IS IMPORTANT: Look at your terminal when it fails!
            print(f"ERROR DETAILS: {e}")

    def open_game(self):
        # Create a new top-level window for the game
        game_window = Toplevel(self.Window)
        # Start the game and pass the callback function
        snake.SnakeGame(game_window, self.send_score)

    def send_score(self, score):
        # This function runs when the game ends
        print(f"Game finished! Score: {score}")
        # Send a special JSON message to the server
        msg = json.dumps({"action": "game_score", "from": self.name, "score": score})
        self.send(msg)

    def run(self):
        self.login()
        self.Window.mainloop()