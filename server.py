import os
import socket
import threading

HOST = "127.0.0.1"
PORT = 0
LOG_FILE = "chat_server.log"


class ChatServer:
    def __init__(self, host: str, port: int, log_file: str):
        self.host = host
        self.port = port
        self.log_file = log_file
        self.clients = []
        self.clients_lock = threading.Lock()
        self.log_lock = threading.Lock()
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    def write_log(self, event: str):
        line = f"{event}\n"
        with self.log_lock:
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(line)
                f.flush()
        print(event)

    def remove_client(self, client_sock: socket.socket, addr_str: str):
        removed = False
        with self.clients_lock:
            if client_sock in self.clients:
                self.clients.remove(client_sock)
                removed = True
        try:
            client_sock.close()
        except OSError:
            pass
        if removed:
            self.write_log(f"[DISCONNECT] Клієнт {addr_str} відключився")

    def broadcast(self, message: bytes, sender_sock: socket.socket):
        with self.clients_lock:
            targets = list(self.clients)

        disconnected = []
        for client_sock in targets:
            if client_sock is sender_sock:
                continue
            try:
                client_sock.sendall(message)
            except OSError:
                disconnected.append(client_sock)

        for dead_sock in disconnected:
            try:
                dead_addr = f"{dead_sock.getpeername()[0]}:{dead_sock.getpeername()[1]}"
            except OSError:
                dead_addr = "невідома адреса"
            self.remove_client(dead_sock, dead_addr)

    def handle_client(self, client_sock: socket.socket, addr):
        addr_str = f"{addr[0]}:{addr[1]}"
        with self.clients_lock:
            self.clients.append(client_sock)

        self.write_log(f"[CONNECT] Підключився клієнт {addr_str}")

        try:
            while True:
                data = client_sock.recv(1024)
                if not data:
                    break

                text = data.decode("utf-8", errors="replace").strip()
                if not text:
                    continue

                if text == "/quit":
                    break

                formatted = f"[{addr_str}]: {text}"
                self.write_log(f"[MSG] {formatted}")
                self.broadcast((formatted + "\n").encode("utf-8"), client_sock)
        except ConnectionResetError:
            self.write_log(f"[WARN] Клієнт {addr_str} раптово розірвав з'єднання")
        except OSError as exc:
            self.write_log(f"[ERROR] Помилка з'єднання з {addr_str}: {exc}")
        finally:
            self.remove_client(client_sock, addr_str)

    def start(self):
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen()
        actual_host, actual_port = self.server_socket.getsockname()
        pid = os.getpid()

        self.write_log(f"[START] PID={pid}, адреса={actual_host}:{actual_port}")
        print(f"Сервер запущено. PID: {pid} | Адреса: {actual_host} | Порт: {actual_port}")
        print("Натисніть Ctrl+C для зупинки сервера.")

        try:
            while True:
                client_sock, addr = self.server_socket.accept()
                t = threading.Thread(
                    target=self.handle_client,
                    args=(client_sock, addr),
                    daemon=True,
                )
                t.start()
        except KeyboardInterrupt:
            print("\nЗупинка сервера...")
        finally:
            with self.clients_lock:
                active = list(self.clients)
                self.clients.clear()
            for sock in active:
                try:
                    sock.close()
                except OSError:
                    pass
            self.server_socket.close()
            self.write_log("[STOP] Сервер зупинено")


if __name__ == "__main__":
    server = ChatServer(HOST, PORT, LOG_FILE)
    server.start()