import struct
import tkinter as tk
from tkinter import ttk, messagebox
from pymodbus.client import ModbusTcpClient

# =============================
# XINJE XDH PLC - FP64 COMMUNICATION
# =============================

PLC_IP = "192.168.6.6"
PLC_PORT = 502

class XinjePLC:
    def __init__(self, ip, port=502):
        self.ip = ip
        self.port = port
        self.client = ModbusTcpClient(ip, port=port)
        self.connected = False
    
    def connect(self):
        """Connect to PLC"""
        self.connected = self.client.connect()
        return self.connected
    
    def disconnect(self):
        """Disconnect from PLC"""
        if self.connected:
            self.client.close()
            self.connected = False
    
    def write_fp64_to_D(self, d_register, fp64_value):
        """Write FP64 value to D register (uses 4 consecutive D registers)"""
        start_register = d_register  # Changed: No need to subtract 1
        
        if start_register < 0 or start_register > 7996:
            return False, "Invalid D register. Must be D0-D7996"
        
        # Convert FP64 to bytes (little-endian double precision)
        fp64_bytes = struct.pack('<d', fp64_value)
        
        # Convert 8 bytes to 4 registers (16-bit each) in NORMAL order
        registers = []
        for i in range(0, 8, 2):
            reg_value = struct.unpack('<H', fp64_bytes[i:i+2])[0]
            registers.append(reg_value)
        
        # Write to PLC
        response = self.client.write_registers(address=start_register, values=registers)
        
        if response.isError():
            return False, f"Error writing to D{start_register}-D{start_register+3}"
        
        return True, f"Successfully wrote {fp64_value} to D{start_register}, D{start_register+1}, D{start_register+2}, D{start_register+3}\nRegister values: {registers}"
    
    def read_fp64_from_D(self, d_register):
        """Read FP64 value from D register (reads 4 consecutive D registers)"""
        start_register = d_register  # Changed: No need to subtract 1
        
        if start_register < 0 or start_register > 7996:
            return None, "Invalid D register. Must be D0-D7996"
        
        # Read 4 consecutive registers
        response = self.client.read_holding_registers(address=start_register, count=4)
        
        if response.isError():
            return None, f"Error reading from D{start_register}-D{start_register+3}"
        
        registers = response.registers
        
        # Convert 4 registers (16-bit each) back to 8 bytes in NORMAL order
        fp64_bytes = b''
        for reg in registers:
            fp64_bytes += struct.pack('<H', reg)
        
        # Convert 8 bytes back to double
        fp64_value = struct.unpack('<d', fp64_bytes)[0]
        
        return fp64_value, f"Read from D{start_register}-D{start_register+3}\nRegister values: {registers}"


# =============================
# GUI APPLICATION
# =============================

class PLCApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Xinje XDH PLC - FP64 Writer")
        self.root.geometry("600x400")
        self.root.resizable(False, False)
        
        self.plc = XinjePLC(PLC_IP, PLC_PORT)
        self.connected = False
        
        self.create_widgets()
        self.auto_connect()
    
    def create_widgets(self):
        # =============================
        # CONNECTION FRAME
        # =============================
        conn_frame = ttk.LabelFrame(self.root, text="PLC Connection", padding=10)
        conn_frame.pack(fill="x", padx=10, pady=10)
        
        ttk.Label(conn_frame, text="PLC IP:").grid(row=0, column=0, sticky="w", padx=5)
        self.ip_entry = ttk.Entry(conn_frame, width=20)
        self.ip_entry.insert(0, PLC_IP)
        self.ip_entry.grid(row=0, column=1, padx=5)
        
        ttk.Label(conn_frame, text="Port:").grid(row=0, column=2, sticky="w", padx=5)
        self.port_entry = ttk.Entry(conn_frame, width=10)
        self.port_entry.insert(0, str(PLC_PORT))
        self.port_entry.grid(row=0, column=3, padx=5)
        
        self.connect_btn = ttk.Button(conn_frame, text="Connect", command=self.toggle_connection)
        self.connect_btn.grid(row=0, column=4, padx=5)
        
        self.status_label = ttk.Label(conn_frame, text="● Disconnected", foreground="red")
        self.status_label.grid(row=0, column=5, padx=10)
        
        # =============================
        # WRITE FRAME
        # =============================
        write_frame = ttk.LabelFrame(self.root, text="Write FP64 Value", padding=10)
        write_frame.pack(fill="x", padx=10, pady=10)
        
        ttk.Label(write_frame, text="D Register:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.register_entry = ttk.Entry(write_frame, width=15)
        self.register_entry.insert(0, "0")  # Changed: Start from 0
        self.register_entry.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(write_frame, text="FP64 Value:").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.value_entry = ttk.Entry(write_frame, width=30)
        self.value_entry.insert(0, "123.0")
        self.value_entry.grid(row=1, column=1, padx=5, pady=5)
        
        self.write_btn = ttk.Button(write_frame, text="Write to PLC", command=self.write_value, state="disabled")
        self.write_btn.grid(row=2, column=0, columnspan=2, pady=10)
        
        ttk.Label(write_frame, text="Note: D0 will write to D0, D1, D2, D3", foreground="gray").grid(row=3, column=0, columnspan=2, pady=5)
        
        # =============================
        # READ FRAME
        # =============================
        read_frame = ttk.LabelFrame(self.root, text="Read FP64 Value", padding=10)
        read_frame.pack(fill="x", padx=10, pady=10)
        
        ttk.Label(read_frame, text="D Register:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.read_register_entry = ttk.Entry(read_frame, width=15)
        self.read_register_entry.insert(0, "0")  # Changed: Start from 0
        self.read_register_entry.grid(row=0, column=1, padx=5, pady=5)
        
        self.read_btn = ttk.Button(read_frame, text="Read from PLC", command=self.read_value, state="disabled")
        self.read_btn.grid(row=0, column=2, padx=10)
        
        ttk.Label(read_frame, text="Read Value:").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.read_value_label = ttk.Label(read_frame, text="--", foreground="blue", font=("Arial", 12, "bold"))
        self.read_value_label.grid(row=1, column=1, columnspan=2, sticky="w", padx=5, pady=5)
        
        # =============================
        # LOG FRAME
        # =============================
        log_frame = ttk.LabelFrame(self.root, text="Log", padding=10)
        log_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.log_text = tk.Text(log_frame, height=8, wrap="word", state="disabled")
        self.log_text.pack(fill="both", expand=True)
        
        scrollbar = ttk.Scrollbar(self.log_text, command=self.log_text.yview)
        scrollbar.pack(side="right", fill="y")
        self.log_text.config(yscrollcommand=scrollbar.set)
    
    def log(self, message):
        """Add message to log"""
        self.log_text.config(state="normal")
        self.log_text.insert("end", f"{message}\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")
    
    def auto_connect(self):
        """Automatically connect on startup"""
        self.toggle_connection()
    
    def toggle_connection(self):
        """Connect or disconnect from PLC"""
        if not self.connected:
            # Connect
            ip = self.ip_entry.get()
            try:
                port = int(self.port_entry.get())
            except ValueError:
                messagebox.showerror("Error", "Invalid port number")
                return
            
            self.plc = XinjePLC(ip, port)
            if self.plc.connect():
                self.connected = True
                self.status_label.config(text="● Connected", foreground="green")
                self.connect_btn.config(text="Disconnect")
                self.write_btn.config(state="normal")
                self.read_btn.config(state="normal")
                self.log(f"✅ Connected to PLC at {ip}:{port}")
            else:
                messagebox.showerror("Connection Error", f"Failed to connect to PLC at {ip}:{port}")
                self.log(f"❌ Failed to connect to PLC at {ip}:{port}")
        else:
            # Disconnect
            self.plc.disconnect()
            self.connected = False
            self.status_label.config(text="● Disconnected", foreground="red")
            self.connect_btn.config(text="Connect")
            self.write_btn.config(state="disabled")
            self.read_btn.config(state="disabled")
            self.log("🔌 Disconnected from PLC")
    
    def write_value(self):
        """Write FP64 value to PLC"""
        try:
            d_register = int(self.register_entry.get())
            fp64_value = float(self.value_entry.get())
        except ValueError:
            messagebox.showerror("Input Error", "Please enter valid D register number and FP64 value")
            return
        
        success, message = self.plc.write_fp64_to_D(d_register, fp64_value)
        
        if success:
            messagebox.showinfo("Success", message)
            self.log(f"✅ {message}")
        else:
            messagebox.showerror("Write Error", message)
            self.log(f"❌ {message}")
    
    def read_value(self):
        """Read FP64 value from PLC"""
        try:
            d_register = int(self.read_register_entry.get())
        except ValueError:
            messagebox.showerror("Input Error", "Please enter valid D register number")
            return
        
        value, message = self.plc.read_fp64_from_D(d_register)
        
        if value is not None:
            self.read_value_label.config(text=str(value))
            self.log(f"✅ {message}: {value}")
        else:
            self.read_value_label.config(text="Error")
            messagebox.showerror("Read Error", message)
            self.log(f"❌ {message}")
    
    def on_closing(self):
        """Handle window close"""
        if self.connected:
            self.plc.disconnect()
        self.root.destroy()


# =============================
# MAIN PROGRAM
# =============================
if __name__ == "__main__":
    root = tk.Tk()
    app = PLCApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop() 