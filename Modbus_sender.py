from pymodbus.client import ModbusTcpClient
import struct
import time

PLC_IP = "192.168.6.6"
PLC_PORT = 502

def send_points_to_plc(points_list):
   
    client = ModbusTcpClient(PLC_IP, port=PLC_PORT)

    if not client.connect():
        print("PLC connection failed")
        return False

    try:
        timeout = 5  # seconds
        start_time = time.time()


        while True:
            rr = client.read_holding_registers(address=2, count=1)  # Busy = 40003
            if rr.isError():
                print("Read error (busy)")
                return False

            busy = rr.registers[0]
            if busy == 0:
                break

            if time.time() - start_time > timeout:
                print("Timeout: PLC still busy")
                return False

            time.sleep(0.1)

        print("PLC ready")

        # =========================
        # PREPARE DATA (FP64)
        # =========================
        data = []

        for p in points_list:
            x = float(p[0])
            y = float(p[1])

            # Convert x to FP64 registers (4 registers)
            x_bytes = struct.pack('<d', x)  # Little-endian double
            x_regs = [struct.unpack('<H', x_bytes[i:i+2])[0] for i in range(0, 8, 2)]

            # Convert y to FP64 registers (4 registers)
            y_bytes = struct.pack('<d', y)
            y_regs = [struct.unpack('<H', y_bytes[i:i+2])[0] for i in range(0, 8, 2)]

            # Add to data
            data.extend(x_regs + y_regs)

        num_points = len(points_list)

        print(f"Sending {num_points} points (FP64 encoded)")
        print("Data registers length:", len(data))

        # =========================
        # WRITE DATA TO PLC
        # =========================
        wr = client.write_registers(address=10, values=data)  # 40010+
        if wr.isError():
            print("Write error (points)")
            return False

        # Write number of points (integer is okay)
        wr = client.write_register(address=0, value=num_points)  # 40001
        if wr.isError():
            print("Write error (num_points)")
            return False

        # Start command
        wr = client.write_register(address=1, value=1)  # 40002
        if wr.isError():
            print("Write error (start)")
            return False

        print("Start command sent")

        # =========================
        # WAIT FOR DONE SIGNAL
        # =========================
        start_time = time.time()
        while True:
            rr = client.read_holding_registers(address=3, count=1)  # Done = 40004
            if rr.isError():
                print("Read error (done)")
                return False

            done = rr.registers[0]
            if done == 1:
                print("PLC finished execution")
                break

            if time.time() - start_time > timeout:
                print("Timeout waiting for DONE")
                return False

            time.sleep(0.1)

        # =========================
        # RESET START BIT
        # =========================
        client.write_register(address=1, value=0)
        print("Start reset complete")

        return True

    except Exception as e:
        print("Modbus error:", e)
        return False

    finally:
        client.close()