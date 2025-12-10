"""
Created on Tue Jul 22 00:47:05 2014

@author: alina, zzhang
"""

import time
import socket
import select
import sys
import string
import indexer
import json
import pickle as pkl
from chat_utils import *
import chat_group as grp

class Server:
    def __init__(self):
        self.new_clients = [] #list of new sockets of which the user id is not known
        self.logged_name2sock = {} #dictionary mapping username to socket
        self.logged_sock2name = {} # dict mapping socket to user name
        self.all_sockets = []
        self.group = grp.Group()
        #start server
        self.server=socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.bind(SERVER)
        self.server.listen(5)
        self.all_sockets.append(self.server)
        #initialize past chat indices
        self.indices={}
        # sonnet
        # self.sonnet_f = open('AllSonnets.txt.idx', 'rb')
        # self.sonnet = pkl.load(self.sonnet_f)
        # self.sonnet_f.close()
        self.sonnet = indexer.PIndex("AllSonnets.txt")
        self.credentials = {}
        self.leaderboard = {}
    def new_client(self, sock):
        #add to all sockets and to new clients
        print('new client...')
        sock.setblocking(0)
        self.new_clients.append(sock)
        self.all_sockets.append(sock)

    def login(self, sock):
            try:
                msg = json.loads(myrecv(sock))
                if len(msg) > 0:
                    if msg["action"] == "login":
                        name = msg["name"]
                        password = msg.get("password")

                        # 1. Check if user is already logged in
                        if self.group.is_member(name):
                            mysend(sock, json.dumps({"action": "login", "status": "duplicate"}))
                            print(name + ' duplicate login attempt')
                            return

                        # 2. Authentication Logic
                        if name in self.credentials:
                            if self.credentials[name] != password:
                                mysend(sock, json.dumps({"action": "login", "status": "wrong_pass"}))
                                print(name + ' entered wrong password')
                                return
                        else:
                            # New user registration
                            self.credentials[name] = password

                        # 3. Successful Login
                        self.new_clients.remove(sock)
                        self.logged_name2sock[name] = sock
                        self.logged_sock2name[sock] = name
                        self.group.join(name)
                        
                        # Create the index (storage) for this user's chat history
                        self.indices[name] = indexer.Index(name)
                        # ------------------------
                        
                        print(name + ' logged in')
                        mysend(sock, json.dumps({"action": "login", "status": "ok"}))

                    else:
                        print('wrong code received')
                else:
                    self.logout(sock)
            except Exception as e:
                print("Login Error:", e)
                self.all_sockets.remove(sock)

    def logout(self, sock):
        #remove sock from all lists
        name = self.logged_sock2name[sock]
        pkl.dump(self.indices[name], open(name + '.idx','wb'))
        del self.indices[name]
        del self.logged_name2sock[name]
        del self.logged_sock2name[sock]
        self.all_sockets.remove(sock)
        self.group.leave(name)
        sock.close()

#==============================================================================
# main command switchboard
#==============================================================================
    def handle_msg(self, from_sock):
        #read msg code
        msg = myrecv(from_sock)
        if len(msg) > 0:
#==============================================================================
# handle connect request
#==============================================================================
            msg = json.loads(msg)
            if msg["action"] == "connect":
                to_name = msg["target"]
                from_name = self.logged_sock2name[from_sock]
                if to_name == from_name:
                    msg = json.dumps({"action":"connect", "status":"self"})
                # connect to the peer
                elif self.group.is_member(to_name):
                    to_sock = self.logged_name2sock[to_name]
                    self.group.connect(from_name, to_name)
                    the_guys = self.group.list_me(from_name)
                    msg = json.dumps({"action":"connect", "status":"success"})
                    for g in the_guys[1:]:
                        to_sock = self.logged_name2sock[g]
                        mysend(to_sock, json.dumps({"action":"connect", "status":"request", "from":from_name}))
                else:
                    msg = json.dumps({"action":"connect", "status":"no-user"})
                mysend(from_sock, msg)
#==============================================================================
# handle messeage exchange: one peer for now. will need multicast later
#==============================================================================
            elif msg["action"] == "exchange":
                from_name = self.logged_sock2name[from_sock]
                the_guys = self.group.list_me(from_name)
                
                # --- AI IMAGE GENERATION LOGIC (NEW) ---
                text = msg["message"]
                
                # Check if the user wants an AI picture
                if text.startswith("/aipic:"):
                    # 1. Extract the prompt (remove "/aipic:" and spaces)
                    prompt = text[7:].strip()
                    
                    # 2. Create the API URL (We use Pollinations.ai for free generation)
                    # We replace spaces with %20 so the URL is valid
                    safe_prompt = prompt.replace(" ", "%20")
                    image_url = f"https://image.pollinations.ai/prompt/{safe_prompt}"
                    
                    # 3. Format the message so the GUI knows it's an image
                    # We verify the prompt isn't empty
                    if len(prompt) > 0:
                        said = f"[IMAGE]: {image_url}"
                        print(f"Generating AI Image for {from_name}: {prompt}")
                    else:
                        said = f"[{from_name}]: (Empty AI prompt)"
                else:
                    # Normal text message processing
                    said = text_proc(msg["message"], from_name)
                # ---------------------------------------

                self.indices[from_name].add_msg_and_index(said)
                for g in the_guys:
                    if g != from_name:
                        to_sock = self.logged_name2sock[g]
                        self.indices[g].add_msg_and_index(said)
                        mysend(to_sock, json.dumps(
                            {"action": "exchange", "from": from_name, "message": said}))
#==============================================================================
#                 listing available peers
#==============================================================================
            elif msg["action"] == "list":
                from_name = self.logged_sock2name[from_sock]
                msg = self.group.list_all()
                mysend(from_sock, json.dumps({"action":"list", "results":msg}))
#==============================================================================
#             retrieve a sonnet
#==============================================================================
            elif msg["action"] == "poem":
                poem_indx = int(msg["target"])
                from_name = self.logged_sock2name[from_sock]
                print(from_name + ' asks for ', poem_indx)
                poem = self.sonnet.get_poem(poem_indx)
                poem = '\n'.join(poem).strip()
                print('here:\n', poem)
                mysend(from_sock, json.dumps({"action":"poem", "results":poem}))
#==============================================================================
#                 time
#==============================================================================
            elif msg["action"] == "time":
                ctime = time.strftime('%d.%m.%y,%H:%M', time.localtime())
                mysend(from_sock, json.dumps({"action":"time", "results":ctime}))
#==============================================================================
#                 search
#==============================================================================
            elif msg["action"] == "search":
                term = msg["target"]
                from_name = self.logged_sock2name[from_sock]
                print('search for ' + from_name + ' for ' + term)
                # search_rslt = (self.indices[from_name].search(term))
                search_rslt = '\n'.join([x[-1] for x in self.indices[from_name].search(term)])
                print('server side search: ' + search_rslt)
                mysend(from_sock, json.dumps({"action":"search", "results":search_rslt}))
#==============================================================================
# the "from" guy has had enough (talking to "to")!
#==============================================================================
            elif msg["action"] == "disconnect":
                from_name = self.logged_sock2name[from_sock]
                the_guys = self.group.list_me(from_name)
                self.group.disconnect(from_name)
                the_guys.remove(from_name)
                if len(the_guys) == 1:  # only one left
                    g = the_guys.pop()
                    to_sock = self.logged_name2sock[g]
                    mysend(to_sock, json.dumps({"action":"disconnect"}))
#==============================================================================
#                 the "from" guy really, really has had enough
#==============================================================================

            elif msg["action"] == "game_score":
                player = msg["from"]
                score = int(msg["score"])
                
                # Update high score if new score is higher
                current_high = self.leaderboard.get(player, 0)
                if score > current_high:
                    self.leaderboard[player] = score
                
                # Create the Leaderboard Text
                # Sort by score descending
                sorted_scores = sorted(self.leaderboard.items(), key=lambda x: x[1], reverse=True)
                
                board_str = "\n🏆 === SNAKE LEADERBOARD === 🏆\n"
                for rank, (name, s) in enumerate(sorted_scores, 1):
                    board_str += f"{rank}. {name}: {s}\n"
                board_str += "=============================\n"
                
                # Broadcast this message to EVERYONE (including the player)
                # We reuse the "exchange" format so clients display it automatically
                
                # We iterate over all logged-in users
                for sock in self.logged_name2sock.values():
                    mysend(sock, json.dumps({
                        "action": "exchange", 
                        "from": "SYSTEM", 
                        "message": board_str
                    }))

        else:
            #client died unexpectedly
            self.logout(from_sock)

#==============================================================================
# main loop, loops *forever*
#==============================================================================
    def run(self):
        print ('starting server...')
        while(1):
           read,write,error=select.select(self.all_sockets,[],[])
           print('checking logged clients..')
           for logc in list(self.logged_name2sock.values()):
               if logc in read:
                   self.handle_msg(logc)
           print('checking new clients..')
           for newc in self.new_clients[:]:
               if newc in read:
                   self.login(newc)
           print('checking for new connections..')
           if self.server in read :
               #new client request
               sock, address=self.server.accept()
               self.new_client(sock)

def main():
    server=Server()
    server.run()

main()
