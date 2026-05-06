import asyncio
import os
import websockets

rooms = {}

async def handler(websocket, path):
    try:
        # Ersten Befehl empfangen (z.B. "HOST:BEAT123" oder "JOIN:BEAT123")
        msg = await websocket.recv()
        
        # Für Datei-Bytes überspringen wir das (falls versehentlich was reinkommt)
        if isinstance(msg, bytes): return
        
        msg = msg.strip()
        if ":" not in msg: return

        command, room_code = msg.split(':', 1)

        if command == "HOST":
            rooms[room_code] = websocket
            print(f"[+] Raum {room_code} erstellt")
            
            # Warten, bis die Verbindung getrennt wird (oder ein Client joint)
            try:
                await websocket.wait_closed()
            finally:
                if room_code in rooms:
                    del rooms[room_code]
            
        elif command == "JOIN":
            if room_code in rooms:
                host_socket = rooms[room_code]
                del rooms[room_code] # Raum schließen für andere
                print(f"[+] Jemand ist Raum {room_code} beigetreten!")

                # Beiden das Go-Signal geben
                await host_socket.send("START_TRANSFER|")
                await websocket.send("START_TRANSFER|")

                # Tunnel-Funktion für beide Richtungen
                async def relay(source, target):
                    try:
                        async for data in source:
                            await target.send(data)
                    except:
                        pass

                # Beide Richtungen gleichzeitig weiterleiten
                await asyncio.gather(
                    relay(host_socket, websocket),
                    relay(websocket, host_socket)
                )
            else:
                await websocket.send("ERROR|")
    except Exception as e:
        print(f"Fehler: {e}")

async def main():
    port = int(os.environ.get("PORT", 10000))
    print(f"ProdWave WebSocket Server läuft auf Port {port}...")
    # Den WebSocket-Server starten
    async with websockets.serve(handler, "0.0.0.0", port, max_size=None):
        await asyncio.Future()  # Läuft ewig

if __name__ == "__main__":
    asyncio.run(main())