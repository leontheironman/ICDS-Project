import socket
import time

# use local loop back address by default
#CHAT_IP = '127.0.0.1'
# CHAT_IP = socket.gethostbyname(socket.gethostname())
CHAT_IP = ''#socket.gethostbyname(socket.gethostname())

CHAT_PORT = 1112
SERVER = (CHAT_IP, CHAT_PORT)

menu = "\n++++ Choose one of the following commands\n \
        time: calendar time in the system\n \
        who: to find out who else are there\n \
        c _peer_: to connect to the _peer_ and chat\n \
        ? _term_: to search your chat logs where _term_ appears\n \
        p _#_: to get number <#> sonnet\n \
        q: to leave the chat system\n\n"

S_OFFLINE   = 0
S_CONNECTED = 1
S_LOGGEDIN  = 2
S_CHATTING  = 3

SIZE_SPEC = 5

CHAT_WAIT = 0.2

def print_state(state):
    print('**** State *****::::: ')
    if state == S_OFFLINE:
        print('Offline')
    elif state == S_CONNECTED:
        print('Connected')
    elif state == S_LOGGEDIN:
        print('Logged in')
    elif state == S_CHATTING:
        print('Chatting')
    else:
        print('Error: wrong state')

def mysend(s, msg):
    # 1. Encode the message to bytes FIRST (supports Emojis)
    msg_bytes = msg.encode('utf-8')
    
    # 2. Calculate the length of the BYTES (not the string characters)
    size = len(msg_bytes)
    
    # 3. Create the header (ensure it is 5 chars long)
    header = ('0' * SIZE_SPEC + str(size))[-SIZE_SPEC:]
    
    # 4. Combine header (also bytes) + message bytes
    total_data = header.encode('utf-8') + msg_bytes
    
    # 5. Send loop
    total_sent = 0
    while total_sent < len(total_data):
        sent = s.send(total_data[total_sent:])
        if sent == 0:
            print('server disconnected')
            break
        total_sent += sent

def myrecv(s):
    # 1. Receive the size (header)
    size_data = b''
    while len(size_data) < SIZE_SPEC:
        chunk = s.recv(SIZE_SPEC - len(size_data))
        if not chunk:
            print('disconnected')
            return ''
        size_data += chunk
        
    # Convert header bytes to integer
    try:
        size = int(size_data.decode('utf-8'))
    except ValueError:
        return ''
    
    # 2. Receive the actual message BYTES
    # We must receive bytes first, THEN decode at the end
    received_bytes = b''
    while len(received_bytes) < size:
        chunk = s.recv(size - len(received_bytes))
        if not chunk:
            print('disconnected')
            return ''
        received_bytes += chunk
        
    # 3. Decode everything at once (Safe for Emojis)
    return received_bytes.decode('utf-8')

def text_proc(text, user):
    ctime = time.strftime('%d.%m.%y,%H:%M', time.localtime())
    return('(' + ctime + ') ' + user + ' : ' + text) # message goes directly to screen
