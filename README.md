# OS Process & Memory Management Visualizer

A desktop GUI application built with Python and Tkinter that simulates 
OS-level process scheduling and memory allocation in real time.

## Features
- FCFS and SJF scheduling algorithms
- First-fit memory allocation & deallocation with block merging
- Live process state tracking (Ready → Running → Terminated)
- Visual memory block map (green = free, red = allocated)
- Completion time & waiting time calculation

## Requirements
- Python 3.x (Tkinter included by default)

## Run
```bash
python final_os_project.py
```

## Algorithms Supported
| Algorithm | Description |
|-----------|-------------|
| FCFS | First Come First Serve |
| SJF | Shortest Job First |
