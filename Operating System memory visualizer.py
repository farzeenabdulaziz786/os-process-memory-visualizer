import tkinter as tk
from tkinter import ttk, messagebox
import time
import threading


# Class to represent a process
class Process:
    def __init__(self, pid, burst_time, memory_req, arrival_time):
        self.pid = pid
        self.burst_time = burst_time
        self.remaining_time = burst_time  # For Round Robin
        self.memory_req = memory_req
        self.state = "Ready"  # Possible states: Ready, Running, Terminated
        self.arrival_time = arrival_time
        self.completion_time = None
        self.waiting_time = None


# Class to manage memory allocation
class MemoryManager:
    def __init__(self, total_memory):
        self.total_memory = total_memory
        self.memory_blocks = [{"start": 0, "size": total_memory, "free": True}]

    def allocate_memory(self, process):
        for block in self.memory_blocks:
            if block["free"] and block["size"] >= process.memory_req:
                block["free"] = False
                allocated_block = {
                    "start": block["start"],
                    "size": process.memory_req,
                    "free": False,
                }
                block["start"] += process.memory_req
                block["size"] -= process.memory_req
                self.memory_blocks.insert(self.memory_blocks.index(block), allocated_block)
                return True
        return False

    def deallocate_memory(self, process):
        for block in self.memory_blocks:
            if not block["free"] and block["size"] == process.memory_req:
                block["free"] = True
                self._merge_free_blocks()
                return True
        return False

    def _merge_free_blocks(self):
        merged_blocks = []
        for block in self.memory_blocks:
            if merged_blocks and merged_blocks[-1]["free"] and block["free"]:
                merged_blocks[-1]["size"] += block["size"]
            else:
                merged_blocks.append(block)
        self.memory_blocks = merged_blocks


# Main GUI application class
class OSVisualizer:
    def __init__(self, root):
        self.root = root
        self.root.title("Process and Memory Management Visualizer")
        self.root.geometry("1300x850")
        self.root.configure(bg="#eef2f3")

        self.process_list = []
        self.completed_processes = []
        self.memory_manager = MemoryManager(total_memory=200)
        self.scheduler_running = True
        self.time_quantum = 2  # For Round Robin
        self.selected_algorithm = "FCFS"
        self.current_time = 0

        # Setting up the GUI
        self.setup_frames()

        # Start scheduler in a separate thread
        threading.Thread(target=self.scheduler_loop, daemon=True).start()

    def setup_frames(self):
        # Title Label
        title_label = tk.Label(
            self.root,
            text="Process and Memory Management Visualizer",
            font=("Helvetica", 22, "bold"),
            bg="#eef2f3",
            fg="#2b6777",
        )
        title_label.pack(pady=10)

        # Main Frame for Layout
        self.main_frame = tk.Frame(self.root, bg="#ffffff", bd=2, relief=tk.RIDGE)
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        # Left Pane: Process List
        self.process_frame = tk.Frame(self.main_frame, bg="#dde7f0", bd=2, relief=tk.RIDGE)
        self.process_frame.place(x=10, y=10, width=550, height=600)

        process_label = tk.Label(
            self.process_frame,
            text="Process List",
            font=("Helvetica", 16, "bold"),
            bg="#dde7f0",
            fg="#2b6777",
        )
        process_label.pack(pady=5)

        self.process_tree = ttk.Treeview(
            self.process_frame,
            columns=("PID", "State", "Burst Time", "Arrival Time", "Completion Time", "Waiting Time"),
            show="headings",
            height=20,
        )
        self.process_tree.heading("PID", text="PID")
        self.process_tree.heading("State", text="State")
        self.process_tree.heading("Burst Time", text="Burst Time")
        self.process_tree.heading("Arrival Time", text="Arrival Time")
        self.process_tree.heading("Completion Time", text="Completion Time")
        self.process_tree.heading("Waiting Time", text="Waiting Time")
        self.process_tree.column("PID", width=50, anchor="center")
        self.process_tree.column("State", width=100, anchor="center")
        self.process_tree.column("Burst Time", width=100, anchor="center")
        self.process_tree.column("Arrival Time", width=100, anchor="center")
        self.process_tree.column("Completion Time", width=120, anchor="center")
        self.process_tree.column("Waiting Time", width=100, anchor="center")
        self.process_tree.pack(fill=tk.BOTH, padx=10, pady=10)

        # Right Pane: Memory Visualization
        self.memory_frame = tk.Frame(self.main_frame, bg="#f7dfd4", bd=2, relief=tk.RIDGE)
        self.memory_frame.place(x=570, y=10, width=700, height=600)

        memory_label = tk.Label(
            self.memory_frame,
            text="Memory Visualization",
            font=("Helvetica", 16, "bold"),
            bg="#f7dfd4",
            fg="#d9534f",
        )
        memory_label.pack(pady=5)

        self.memory_canvas = tk.Canvas(self.memory_frame, bg="white", width=680, height=500)
        self.memory_canvas.pack(pady=10, padx=10)

        # Controls Frame
        self.control_frame = tk.Frame(self.root, bg="#eef2f3")
        self.control_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=10)

        add_btn = tk.Button(
            self.control_frame,
            text="Add Process",
            command=self.add_process,
            font=("Helvetica", 12, "bold"),
            bg="#28a745",
            fg="white",
            padx=10,
            pady=5,
        )
        add_btn.pack(side=tk.LEFT, padx=10)

        clear_btn = tk.Button(
            self.control_frame,
            text="Clear Completed",
            command=self.clear_completed_processes,
            font=("Helvetica", 12, "bold"),
            bg="#ffc107",
            fg="black",
            padx=10,
            pady=5,
        )
        clear_btn.pack(side=tk.LEFT, padx=10)

        reset_btn = tk.Button(
            self.control_frame,
            text="Reset Scheduler",
            command=self.reset_scheduler,
            font=("Helvetica", 12, "bold"),
            bg="#dc3545",
            fg="white",
            padx=10,
            pady=5,
        )
        reset_btn.pack(side=tk.LEFT, padx=10)

        self.algo_menu = ttk.Combobox(
            self.control_frame,
            values=["FCFS", "SJF"],
            state="readonly",
            font=("Helvetica", 12),
        )
        self.algo_menu.current(0)
        self.algo_menu.bind("<<ComboboxSelected>>", self.update_algorithm)
        self.algo_menu.pack(side=tk.LEFT, padx=10)

        view_memory_btn = tk.Button(
            self.control_frame,
            text="View Memory Status",
            command=self.show_memory_status,
            font=("Helvetica", 12, "bold"),
            bg="#17a2b8",
            fg="white",
            padx=10,
            pady=5,
        )
        view_memory_btn.pack(side=tk.RIGHT, padx=10)

        stop_btn = tk.Button(
            self.control_frame,
            text="Stop Scheduler",
            command=self.stop_scheduler,
            font=("Helvetica", 12, "bold"),
            bg="#6c757d",
            fg="white",
            padx=10,
            pady=5,
        )
        stop_btn.pack(side=tk.RIGHT, padx=10)

        # Status Bar
        self.status_label = tk.Label(
            self.root,
            text="Scheduler Running...",
            bd=1,
            relief=tk.SUNKEN,
            anchor=tk.W,
            font=("Helvetica", 10),
            bg="#eef2f3",
            fg="#666666",
        )
        self.status_label.pack(fill=tk.X, side=tk.BOTTOM)

    def add_process(self):
        def add_manual_process():
            pid = len(self.process_list) + 1
            try:
                burst_time = int(burst_entry.get())
                memory_req = int(memory_entry.get())
                arrival_time = int(arrival_entry.get())
                if burst_time <= 0 or memory_req <= 0 or arrival_time < 0:
                    raise ValueError
                process = Process(pid, burst_time, memory_req, arrival_time)
                self.process_list.append(process)
                self.update_gui()
                popup.destroy()
            except ValueError:
                messagebox.showerror("Invalid Input", "Please enter valid positive integers.")
            

        popup = tk.Toplevel(self.root)
        popup.title("Add Process")
        popup.geometry("300x300")
        popup.configure(bg="#f7f7f7")

        tk.Label(popup, text="Burst Time:", font=("Helvetica", 12), bg="#f7f7f7").pack(pady=10)
        burst_entry = tk.Entry(popup, font=("Helvetica", 12))
        burst_entry.pack(pady=5)

        tk.Label(popup, text="Memory Requirement:", font=("Helvetica", 12), bg="#f7f7f7").pack(pady=10)
        memory_entry = tk.Entry(popup, font=("Helvetica", 12))
        memory_entry.pack(pady=5)

        tk.Label(popup, text="Arrival Time:", font=("Helvetica", 12), bg="#f7f7f7").pack(pady=10)
        arrival_entry = tk.Entry(popup, font=("Helvetica", 12))
        arrival_entry.pack(pady=5)

        tk.Button(
            popup,
            text="Add",
            font=("Helvetica", 12, "bold"),
            bg="#4caf50",
            fg="white",
            command=add_manual_process,
        ).pack(pady=20)

    def clear_completed_processes(self):
        self.completed_processes.clear()
        self.update_gui()

    def reset_scheduler(self):
        self.scheduler_running = False
        self.process_list.clear()
        self.completed_processes.clear()
        self.memory_manager = MemoryManager(total_memory=200)
        self.current_time = 0
        self.update_gui()
        self.status_label.config(text="Scheduler Reset.")

    def show_memory_status(self):
        status = "\n".join(
            [
                f"Start: {block['start']}, Size: {block['size']}, Free: {block['free']}"
                for block in self.memory_manager.memory_blocks
            ]
        )
        messagebox.showinfo("Memory Status", status)

    def stop_scheduler(self):
        self.scheduler_running = False
        self.status_label.config(text="Scheduler Stopped.")

    def update_algorithm(self, event=None):
        self.selected_algorithm = self.algo_menu.get()

    def scheduler_loop(self):
        while self.scheduler_running:
            if self.process_list:
                if self.selected_algorithm == "FCFS":
                    self.run_fcfs()
                elif self.selected_algorithm == "SJF":
                    self.run_sjf()
            time.sleep(1)
            self.current_time += 1

    def run_fcfs(self):
        if self.process_list:
            current_process = self.process_list.pop(0)
            current_process.state = "Running"
            self.memory_manager.allocate_memory(current_process)
            self.update_gui()

            time.sleep(current_process.burst_time)

            self.memory_manager.deallocate_memory(current_process)
            current_process.state = "Terminated"
            current_process.completion_time = self.current_time + current_process.burst_time
            current_process.waiting_time = current_process.completion_time - current_process.burst_time

            self.completed_processes.append(current_process)
            self.update_gui()

    def update_gui(self):
        # Update Process Table (ensure processes are not duplicated)
        for i in self.process_tree.get_children():
            self.process_tree.delete(i)

        all_processes = self.process_list + self.completed_processes
        for process in all_processes:
            self.process_tree.insert(
                "",
                "end",
                values=(
                    process.pid,
                    process.state,
                    process.burst_time,
                    process.arrival_time,
                    process.completion_time if process.completion_time else "-",
                    process.waiting_time if process.waiting_time else "-",
                ),
            )

        # Update Memory Visualization (unchanged)
        self.memory_canvas.delete("all")
        y = 0
        for block in self.memory_manager.memory_blocks:
            color = "green" if block["free"] else "red"
            self.memory_canvas.create_rectangle(10, y, 680, y + block["size"] * 4, fill=color)
            self.memory_canvas.create_text(
                340,
                y + (block["size"] * 2),
                text=f"Start: {block['start']} | Size: {block['size']}",
                fill="white" if color == "red" else "black",
                font=("Helvetica", 10),
            )
            y += block["size"] * 4


# Main execution
if __name__ == "__main__":
    root = tk.Tk()
    app = OSVisualizer(root)
    root.mainloop()
