# -*- coding: utf-8 -*-
"""
Created on Tue Sep 24 13:09:21 2024

@author: TBates
"""

import os
import sys
import numpy as np
import tkinter as tk
from tkinter import ttk, messagebox,font
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.animation import FuncAnimation
import threading
import automation1 as a1
import socket
import gc
import time
import json
import ctypes
import queue

from Test import straightness_flatness
from plot_manager import PlotManager
from SerialHandler import serial_com

sys.path.append(r"K:\10. Released Software\Systems Manufacturing Support\Shared")
#sys.path.append(r"C:\Users\tbates\Python\shared")
from Logger import TextLogger

# Define Automation1 Studio-inspired color palette
BACKGROUND = "#F0F0F0"  # Light gray background
WHITE = "#FFFFFF"  # Pure white for input fields
BLUE_PRIMARY = "#0078D4"  # Aerotech blue
BLUE_HOVER = "#106EBE"  # Slightly darker blue for hover
BLUE_ACTIVE = "#005A9E"  # Darker blue for clicking
TEXT_PRIMARY = "#252423"  # Darker gray for primary text
TEXT_SECONDARY = "#484644"  # Medium gray for secondary text
BORDER = "#E1E1E1"  # Light border color
DISABLED_BG = "#F3F2F1"  # Slightly darker than background for disabled
DISABLED_FG = "#A19F9D"  # Muted text for disabled elements

rawforward = []

plot_mean = 0

clientsocket = None
# Initialize global variables and states
# Create separate queues for forward and reverse data
forward_queue = queue.Queue(maxsize=2)
# Global lists to accumulate data
forwarddata = []
feedback = []
forward = []
clientsocket = None
plot_thread = None
server_ready_event = threading.Event()
test_thread = None
server_thread = None
controller = None
is_plot_running = False  # Ensure this is defined globally
ani = None
# Initialize plot line objects as None
forward_line = None
reverse_line = None
server_running = True  # Add a global flag to control server loop

# JSON file path to store user inputs
USER_DATA_FILE = os.path.join(os.environ["USERPROFILE"], "Documents", "user_data.json")

# Keep existing global variables but remove those now handled by managers
global test_manager, plot_manager

def save_user_inputs(data):
    """
    Save user inputs to a JSON file.

    Args:
        data (dict): Dictionary containing user inputs.
    """
    # Open the file in write mode
    with open(USER_DATA_FILE, 'w') as f:
        # Dump the data to the file as a JSON
        json.dump(data, f)

def load_user_inputs():
    """
    Load user inputs from a JSON file.

    This function reads the contents of the user data JSON file and returns it as a dictionary.
    If the file does not exist, an empty dictionary is returned.

    Returns:
        dict: A dictionary containing user inputs.
    """
    if os.path.exists(USER_DATA_FILE):
        with open(USER_DATA_FILE, 'r') as f:
            return json.load(f)
    return {}

def UI():
    """Main UI function"""
    global ani, window, ax, queue, test_type, units, plot_manager
    
    # Initialize global variables
    test_type = 'None'
    units = 'mm'
    plot_manager = None
    
    # Load stored user inputs
    stored_data = load_user_inputs()
    
    # Initialize Tkinter window with Automation1 styling
    window = tk.Tk()
    window.title("Straightness and Flatness Testing")
    window.configure(bg=BACKGROUND)
    
    # Create and configure style
    style = ttk.Style()
    style.theme_use('clam')
    
    # Section headers with modern styling
    section_font = font.Font(family="Segoe UI", size=9, weight="bold")
    section_style = {
        "bg": BACKGROUND,
        "fg": TEXT_SECONDARY,
        "font": section_font,
        "pady": 5
    }
    
    # Configure modern styles for ttk widgets
    style.configure('TButton', 
                   padding=10, 
                   font=('Segoe UI', 10),
                   background=BLUE_PRIMARY,
                   foreground=WHITE)
    
    style.configure('TLabel',
                   font=('Segoe UI', 10),
                   background=BACKGROUND,
                   foreground=TEXT_PRIMARY)
    
    style.configure('TEntry',
                   padding=5,
                   font=('Segoe UI', 10),
                   foreground=TEXT_PRIMARY)
    
    style.configure('TOptionMenu',
                   padding=5,
                   font=('Segoe UI', 10),
                   foreground=TEXT_PRIMARY)
    
    # Additional modern styles
    style.configure('Card.TFrame',
                   background=BACKGROUND,
                   relief='solid',
                   borderwidth=1)
    
    style.configure('Header.TLabel',
                   font=('Segoe UI', 12, 'bold'),
                   foreground=TEXT_PRIMARY,
                   background=WHITE)
    
    style.configure('Field.TLabel',
                   font=('Segoe UI', 10),
                   background=WHITE,
                   foreground=TEXT_PRIMARY)
    
    style.configure('Modern.TEntry',
                   padding=5,
                   relief='solid',
                   borderwidth=1,
                   foreground=TEXT_PRIMARY)
    
    style.configure('Modern.TRadiobutton',
                   background=WHITE,
                   font=('Segoe UI', 10),
                   foreground=TEXT_PRIMARY)
    
    style.configure('Modern.TMenubutton',
                   padding=5,
                   relief='solid',
                   background=WHITE,
                   foreground=TEXT_PRIMARY)
    
    style.configure('Primary.TButton',
                   background=BLUE_PRIMARY,
                   foreground=WHITE,
                   padding=10,
                   font=('Segoe UI', 10, 'bold'))
    
    style.configure('Secondary.TButton',
                   background=BACKGROUND,
                   foreground=BLUE_PRIMARY,
                   padding=10,
                   font=('Segoe UI', 10))
    
    style.configure('TSeparator',
                   background=BORDER)

    # Window sizing and positioning
    screen_width = ctypes.windll.user32.GetSystemMetrics(0)
    screen_height = ctypes.windll.user32.GetSystemMetrics(1)
    usable_width = ctypes.windll.user32.GetSystemMetrics(78)
    usable_height = ctypes.windll.user32.GetSystemMetrics(79)
    
    window_width = min(1900, usable_width)
    window_height = min(1000, usable_height)
    
    # Position window at the top of the screen
    x_coordinate = (screen_width - window_width) // 2
    y_coordinate = 10  # 10 pixels from top of screen
    
    window.geometry(f"{window_width}x{window_height}+{x_coordinate}+{y_coordinate}")
    
    # Ensure window is active and visible
    window.lift()
    window.focus_force()
    
    window.resizable(True, False)
    
    # Configure main grid
    window.grid_rowconfigure(0, weight=1)
    window.grid_rowconfigure(1, weight=1)
    window.grid_columnconfigure(0, weight=0)
    window.grid_columnconfigure(1, weight=1)
    
    # Define input frame dimensions
    input_frame_width = 850  # Width for input frame
    input_frame_height = 750  # Height for input frame
    
    # Create modern frames
    input_frame = ttk.Frame(
        master=window,
        padding="10 10 10 10",
        style='Card.TFrame',
        width=input_frame_width,
        height=input_frame_height
    )
    input_frame.grid(row=0, column=0, sticky='nsew', padx=20, pady=10)
    input_frame.grid_propagate(True)
    
    # Configure columns and rows with more space
    input_frame.columnconfigure([0, 1, 2, 3], weight=1, minsize=850 / 4, uniform='column')
    input_frame.rowconfigure([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16], weight=1, minsize=35)  # Reduced minsize from 40

    # Define row indices as attributes of input_frame
    input_frame.h1_row = 0        # First separator
    input_frame.config_label_row = 1  # "CONFIGURATION" header
    input_frame.test_row = 2      # Select Test Type
    input_frame.h2_row = 3        # Second separator
    input_frame.params_label_row = 4  # "TEST PARAMETERS" header
    input_frame.axis_row = 5      # Axis Name
    input_frame.travel_row = 6    # Total Travel
    input_frame.step_row = 7      # Step Size
    input_frame.units_row = 8     # Units
    input_frame.preload_row = 9   # Preload
    input_frame.h3_row = 10       # Third separator
    input_frame.doc_label_row = 11  # "DOCUMENTATION" header
    input_frame.job_row = 12      # Stage Serial Number
    input_frame.stage_row = 13    # Stage Part Number
    input_frame.op_row = 14       # Operator
    input_frame.comm_row = 15     # Comments
    input_frame.h4_row = 16       # Fourth separator
    input_frame.run_row = 17      # Run/Import buttons
    input_frame.out_row = 18      # Output area

    # Configure rows with proper spacing
    input_frame.rowconfigure(list(range(19)), weight=1, minsize=35)
    input_frame.rowconfigure(input_frame.out_row, minsize=4)

    # Create horizontal separators with modern styling
    for row in [input_frame.h1_row, input_frame.h2_row, input_frame.h3_row, input_frame.h4_row]:
        separator = tk.Frame(
            input_frame,
            height=1,
            bg=BORDER,  # Match the border color
            bd=0,
            highlightthickness=0
        )
        separator.grid(row=row, column=0, columnspan=4, sticky='ew', padx=10, pady=10)
        separator.grid_propagate(False)  # Maintain the height

    # Load stored data or set defaults
    axis_value = stored_data.get("axis_name", "X")
    travel_value = stored_data.get("travel", 360)
    step_value = stored_data.get("step_size", 15)
    preload_value = stored_data.get("preload", "0")
    st_serial_value = stored_data.get("stage_serial_number", '"Stage Serial Number"')
    op_value = stored_data.get("operator", '"Your Initials"')
    stage_value = stored_data.get("part_number", '"Part Number"')
    comm_value = stored_data.get("comments", "")

    # Configure plot frame with modern styling
    plot_frame = ttk.Frame(window, padding="10 10 10 10", style='Card.TFrame')
    plot_frame.grid(row=0, column=1, rowspan=2, sticky='nsew', padx=10, pady=10)
    
    # Configure plot frame grid
    plot_frame.grid_rowconfigure(0, weight=1)
    plot_frame.grid_columnconfigure(0, weight=1)
    
    # Ensure the plot column expands properly
    window.grid_columnconfigure(1, weight=3)  # Give more weight to the plot column
    
    # Initialize plot manager
    plot_manager = PlotManager(window, plot_frame)
    
    # Text output frame with modern styling
    text_frame = ttk.Frame(window, padding="10 10 10 10", style='Card.TFrame')
    text_frame.grid(row=1, column=0, sticky='nsew', padx=10, pady=10)
    
    # Configure text widget with modern styling
    txt_outStr = tk.Text(
        text_frame,
        wrap=tk.WORD,
        font=('Consolas', 10),
        fg=TEXT_PRIMARY,
        bg=WHITE,
        insertbackground=TEXT_PRIMARY,
        height=10,
        relief='solid',
        borderwidth=1,
        padx=10,
        pady=10
    )
    txt_outStr.grid(row=0, column=0, sticky='nsew')
    
    # Modern scrollbar
    scrollbar = ttk.Scrollbar(text_frame, orient='vertical', command=txt_outStr.yview)
    scrollbar.grid(row=0, column=1, sticky='ns')
    txt_outStr.configure(yscrollcommand=scrollbar.set)
    
    # Configure text frame grid
    text_frame.grid_rowconfigure(0, weight=1)
    text_frame.grid_columnconfigure(0, weight=1)
    
    # Initialize logger
    text_logger = TextLogger(txt_outStr)
    
    def start_test():
        """Start button callback"""
        try:
            # Disable run button
            btn_run.config(state=tk.DISABLED)
            
            # Get test parameters
            step_size = float(var_step.get())
            travel = float(var_travel.get())
            st_serial = str(var_st_serial.get())
            comments = str(var_comm.get())
            stage = str(var_stage.get())
            op = str(var_op.get())
            preload = int(var_preload.get())
            
            # Initialize plot
            plot_manager.setup_plot(axis)
            
            # Run the test
            sf_test = straightness_flatness(
                axis, step_size, travel, units, test_type, st_serial, 
                comments, stage, op, txt_outStr, window, preload
            )
            
            # Set up data callback
            def on_data_update(positions, measurements, detrended):
                plot_manager.update_plot(positions, measurements, detrended)
            
            # Start the test with the callback
            sf_test.setup_test(reenable_run_button, on_data_update)
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to start test: {str(e)}")
            btn_run.config(state=tk.NORMAL)
    
    def cleanup_resources():
        """Clean up all resources"""
        global plot_manager
        
        # Stop plot
        if plot_manager:
            plot_manager.stop()
            plot_manager = None
            
        # Force garbage collection
        gc.collect()
    
    def on_closing():
        """Handle window closing"""
        try:
            cleanup_resources()
            save_user_inputs({
                "axis": axis,
                "travel": var_travel.get(),
                "step_size": var_step.get(),
                "units": units,
                "preload": var_preload.get(),
                "stage_serial_number": var_st_serial.get(),
                "operator": var_op.get(),
                "part_number": var_stage.get(),
                "comments": var_comm.get()
            })
        finally:
            window.destroy()
    
    # Bind closing protocol
    window.protocol("WM_DELETE_WINDOW", on_closing)
    
    # Create run button
    btn_run = ttk.Button(
        input_frame,
        text="Run Test",
        command=start_test,
        style='Primary.TButton'
    )
    btn_run.grid(row=input_frame.run_row, column=1, columnspan=2, padx=5, pady=5, sticky='ew')
    
    # Base styles that can be extended
    base_style = {
        "bg": BACKGROUND,
        "relief": "flat",
        "padx": 12,
        "pady": 6
    }
    
    # Main input field labels (bolder, darker)
    main_label_style = {
        **base_style,
        "fg": TEXT_PRIMARY,
        "font": ("Segoe UI Semibold", 11),
        "anchor": "w"  # Left-align text
    }
    
    # Supporting field labels (regular weight, slightly lighter)
    supporting_label_style = {
        **base_style,
        "fg": "#252423",  # Match the dark gray
        "font": ("Segoe UI", 10),
        "anchor": "w"  # Left-align text
    }
    
    # Entry field configurations
    entry_style = {
        "relief": "solid",
        "borderwidth": 1,
        "highlightthickness": 1,
        "highlightbackground": BORDER,
        "highlightcolor": BORDER,
        "bg": BACKGROUND,
        "fg": TEXT_PRIMARY,
        "insertbackground": TEXT_PRIMARY
    }

    # Radio button style
    radio_style = {
        "bg": BACKGROUND,
        "fg": TEXT_SECONDARY,
        "selectcolor": WHITE,
        "activebackground": BACKGROUND,
        "activeforeground": BLUE_PRIMARY,
        "font": ("Segoe UI Semibold", 10),
        "cursor": "hand2"
    }

    def test_type_def():
        """
        Defines the test type based on the selection in the dropdown menu.
        """
        global test_type
        if direction.get() == "flat":
            test_type = 'Flatness'
        elif direction.get() == "straight":
            test_type = 'Straightness'
        else:
            test_type = 'None'

    def unit_def(*args):
        """
        Defines the unit of measurement based on the user's selection.
        """
        global units
        if unit_var.get() == "\u03BCm":
            units = 'mm'
        elif unit_var.get() == "in":
            units = 'in'
        else:
            units = 'None'

    def axis_def(*args):
        """
        Defines the axis based on the user's selection.
        """
        global axis
        if var_axis.get() == "Upper":
            axis = "Upper"
        elif var_axis.get() == "Lower":
            axis = "Lower"
        else:
            axis = "None"

    def import_data():
        """
        Imports data from a file and runs the straightness/flatness test.
        """
        try:
            # Get test parameters
            step_size = float(var_step.get())
            travel = float(var_travel.get())
            st_serial = str(var_st_serial.get())
            comments = str(var_comm.get())
            stage = str(var_stage.get())
            op = str(var_op.get())
            preload = int(var_preload.get())

            # Initialize serial handler
            serial_handler = serial_com(2, txt_outStr, units=units)
            
            # Run the test
            sf_test = straightness_flatness(
                axis, step_size, travel, units, test_type, st_serial, 
                comments, stage, op, txt_outStr, window, preload
            )
            
            # Start the test with the callback
            sf_test.import_and_plot_data()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to import data: {str(e)}")
        finally:
            cleanup_resources()

    def reenable_run_button():
        """
        Re-enables the 'Run' button in the UI.
        """
        btn_run.config(state=tk.NORMAL)
        #print("Run button re-enabled.")  

    # Add section headers
    lbl_config = tk.Label(master=input_frame, text="CONFIGURATION", **section_style)
    lbl_config.grid(row=input_frame.config_label_row, column=0, columnspan=3, sticky='w', padx=10)

    lbl_params = tk.Label(master=input_frame, text="TEST PARAMETERS", **section_style)
    lbl_params.grid(row=input_frame.params_label_row, column=0, columnspan=3, sticky='w', padx=10)

    lbl_doc = tk.Label(master=input_frame, text="DOCUMENTATION", **section_style)
    lbl_doc.grid(row=input_frame.doc_label_row, column=0, columnspan=3, sticky='w', padx=10)
    
    # Test Type Selection with modern styling
    lbl_test = tk.Label(input_frame, text="Select Test Type:", **main_label_style)
    lbl_test.grid(row=input_frame.test_row, column=0, padx=5, pady=5)
    
    direction = tk.StringVar(value=0)
    flat = tk.Radiobutton(
        input_frame,
        text="Flatness",
        variable=direction,
        value="flat",
        command=test_type_def,
        **radio_style
    )
    flat.grid(row=input_frame.test_row, column=1, padx=5, pady=5)
    
    straight = tk.Radiobutton(
        input_frame,
        text="Straightness",
        variable=direction,
        value="straight",
        command=test_type_def,
        **radio_style
    )
    straight.grid(row=input_frame.test_row, column=2, padx=5, pady=5)
    
    # Input fields with modern styling
    lbl_axis = tk.Label(input_frame, text="Axis", **main_label_style)
    lbl_axis.grid(row=input_frame.axis_row, column=0, padx=5, pady=5, sticky='w')
    
    var_axis = tk.StringVar(value="Lower")
    var_axis.trace_add('write', axis_def)
    axis_menu = ttk.OptionMenu(
        input_frame,
        var_axis,
        var_axis.get(),
        *["Upper", "Lower"],
        style='Modern.TMenubutton'
    )
    axis_menu.grid(row=input_frame.axis_row, column=1, padx=5, pady=5, sticky='ew')
    
    # Total Travel Input with modern styling
    lbl_travel = tk.Label(input_frame, text="Total Travel", **main_label_style)
    lbl_travel.grid(row=input_frame.travel_row, column=0, padx=5, pady=5, sticky='w')
    
    var_travel = tk.DoubleVar(value=travel_value)
    ent_travel = ttk.Entry(input_frame, textvariable=var_travel, style='Modern.TEntry')
    ent_travel.grid(row=input_frame.travel_row, column=1, padx=5, pady=5, sticky='ew')
    
    # Step Size Input with modern styling
    lbl_step_size = tk.Label(input_frame, text="Step Size", **main_label_style)
    lbl_step_size.grid(row=input_frame.step_row, column=0, padx=5, pady=5, sticky='w')
    
    var_step = tk.DoubleVar(value=step_value)
    ent_step_size = ttk.Entry(input_frame, textvariable=var_step, style='Modern.TEntry')
    ent_step_size.grid(row=input_frame.step_row, column=1, padx=5, pady=5, sticky='ew')
    
    # Units Selection with modern styling
    lbl_units = tk.Label(input_frame, text="Indicator Units:", **main_label_style)
    lbl_units.grid(row=input_frame.units_row, column=0, padx=5, pady=5, sticky='w')
    
    unit_var = tk.StringVar(value='\u03bCm')
    unit_var.trace_add('write', unit_def)
    unit_menu = ttk.OptionMenu(
        input_frame,
        unit_var,
        unit_var.get(),
        *["\u03BCm", "in"],
        style='Modern.TMenubutton'
    )
    unit_menu.grid(row=input_frame.units_row, column=1, padx=5, pady=5, sticky='ew')
    
    # Preload Input with modern styling
    lbl_preload = tk.Label(input_frame, text="Preload", **main_label_style)
    lbl_preload.grid(row=input_frame.preload_row, column=0, padx=5, pady=5, sticky='w')
    
    var_preload = tk.StringVar(value=preload_value)
    ent_preload = ttk.Entry(input_frame, textvariable=var_preload, style='Modern.TEntry')
    ent_preload.grid(row=input_frame.preload_row, column=1, padx=5, pady=5, sticky='ew')
    
    # Documentation fields with modern styling
    lbl_st_serial = tk.Label(input_frame, text="Stage Serial Number", **main_label_style)
    lbl_st_serial.grid(row=input_frame.job_row, column=0, padx=5, pady=5, sticky='w')
    
    var_st_serial = tk.StringVar(value=st_serial_value)
    ent_st_serial = ttk.Entry(input_frame, textvariable=var_st_serial, style='Modern.TEntry')
    ent_st_serial.grid(row=input_frame.job_row, column=1, columnspan=2, padx=5, pady=5, sticky='ew')
    
    lbl_op = tk.Label(input_frame, text="Operator", **main_label_style)
    lbl_op.grid(row=input_frame.op_row, column=0, padx=5, pady=5, sticky='w')
    
    var_op = tk.StringVar(value=op_value)
    ent_op = ttk.Entry(input_frame, textvariable=var_op, style='Modern.TEntry')
    ent_op.grid(row=input_frame.op_row, column=1, columnspan=2, padx=5, pady=5, sticky='ew')
    
    lbl_stage = tk.Label(input_frame, text="Stage Part Number", **main_label_style)
    lbl_stage.grid(row=input_frame.stage_row, column=0, padx=5, pady=5, sticky='w')
    
    var_stage = tk.StringVar(value=stage_value)
    ent_stage = ttk.Entry(input_frame, textvariable=var_stage, style='Modern.TEntry')
    ent_stage.grid(row=input_frame.stage_row, column=1, columnspan=2, padx=5, pady=5, sticky='ew')
    
    lbl_comments = tk.Label(input_frame, text="Comments", **main_label_style)
    lbl_comments.grid(row=input_frame.comm_row, column=0, padx=5, pady=5, sticky='w')
    
    var_comm = tk.StringVar(value=comm_value)
    ent_comments = ttk.Entry(input_frame, textvariable=var_comm, style='Modern.TEntry')
    ent_comments.grid(row=input_frame.comm_row, column=1, columnspan=2, padx=5, pady=5, sticky='ew')
    
    # Action buttons with modern styling
    btn_import = ttk.Button(
        input_frame,
        text="Import Data",
        command=import_data,
        style='Secondary.TButton'
    )
    btn_import.grid(row=input_frame.run_row, column=0, padx=5, pady=5, sticky='ew')

    # Start main loop
    window.mainloop()

if __name__ == "__main__":
    UI()
