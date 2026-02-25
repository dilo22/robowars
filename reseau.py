import json

def send_json(sock, obj):
    data = (json.dumps(obj) + "\n").encode("utf-8")
    sock.sendall(data)

def recv_lines(sock):
    # gènèrateur de lignes
    buffer = b""
    while True:
        chunk = sock.recv(4096)
        if not chunk:
            return
        buffer += chunk
        while b"\n" in buffer:
            line, buffer = buffer.split(b"\n", 1)
            yield line.decode("utf-8")

def recv_json_messages(sock):
    for line in recv_lines(sock):
        if line.strip():
            yield json.loads(line)
