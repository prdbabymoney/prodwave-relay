import socket
import threading
import os

# Hier speichern wir die wartenden Hosts ab (Raum-Code -> Socket)
rooms = {}

def handle_client(client_socket, addr):
    try:
        # Ersten Befehl empfangen (z.B. "HOST:BEAT123" oder "JOIN:BEAT123")
        msg = client_socket.recv(1024).decode('utf-8').strip()
        if not msg or ":" not in msg:
            return

        command, room_code = msg.split(':', 1)

        if command == "HOST":
            rooms[room_code] = client_socket
            print(f"[+] Raum {room_code} erstellt von {addr}")
            
        elif command == "JOIN":
            if room_code in rooms:
                host_socket = rooms[room_code]
                del rooms[room_code] # Raum aus der Warteliste nehmen
                print(f"[+] {addr} ist Raum {room_code} beigetreten!")

                # Signal an beide senden, dass die Verbindung steht
                host_socket.sendall(b"START_TRANSFER|")
                client_socket.sendall(b"START_TRANSFER|")

                # Tunnel starten: Daten in beide Richtungen durchleiten
                threading.Thread(target=relay, args=(host_socket, client_socket)).start()
                threading.Thread(target=relay, args=(client_socket, host_socket)).start()
            else:
                client_socket.sendall(b"ERROR|")
                client_socket.close()
    except Exception as e:
        print(f"Fehler bei {addr}: {e}")

def relay(source, destination):
    # Leitet alle eingehenden Datenpakete direkt an den anderen weiter
    try:
        while True:
            data = source.recv(4096)
            if not data:
                break
            destination.sendall(data)
    except:
        pass
    finally:
        source.close()
        destination.close()

def main():
    # Render.com gibt den Port automatisch vor (Standard 10000)
    port = int(os.environ.get("PORT", 10000))
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('0.0.0.0', port))
    server.listen(10)
    
    print(f"ProdWave Server läuft auf Port {port}...")

    while True:
        client, addr = server.accept()
        threading.Thread(target=handle_client, args=(client, addr)).start()

if __name__ == "__main__":
    main()