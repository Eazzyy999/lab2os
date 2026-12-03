import socket
import sys
import threading

HOST = "127.0.0.1"


def receive_messages(sock: socket.socket, stop_event: threading.Event):
    while not stop_event.is_set():
        try:
            data = sock.recv(1024)
            if not data:
                print("\n[INFO] Сервер закрив з'єднання.")
                stop_event.set()
                break
            sys.stdout.write("\r" + data.decode("utf-8", errors="replace"))
            sys.stdout.write("> ")
            sys.stdout.flush()
        except OSError:
            if not stop_event.is_set():
                print("\n[INFO] З'єднання із сервером втрачено.")
                stop_event.set()
            break


def main():
    if len(sys.argv) < 2:
        print("Використання: python client.py <порт_сервера>")
        sys.exit(1)

    port = int(sys.argv[1])
    stop_event = threading.Event()

    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        client_socket.connect((HOST, port))
    except OSError as exc:
        print(f"Не вдалося підключитися до {HOST}:{port} — {exc}")
        sys.exit(1)

    print(f"Підключено до {HOST}:{port}. Введіть повідомлення або /quit для виходу.")

    listener = threading.Thread(
        target=receive_messages,
        args=(client_socket, stop_event),
        daemon=True,
    )
    listener.start()

    try:
        while not stop_event.is_set():
            sys.stdout.write("> ")
            sys.stdout.flush()
            msg = sys.stdin.readline()
            if not msg:
                break
            text = msg.strip()
            if not text:
                continue

            client_socket.sendall((text + "\n").encode("utf-8"))
            if text == "/quit":
                stop_event.set()
                break
    except KeyboardInterrupt:
        stop_event.set()
    finally:
        try:
            client_socket.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        client_socket.close()
        print("Відключено від сервера.")


if __name__ == "__main__":
    main()