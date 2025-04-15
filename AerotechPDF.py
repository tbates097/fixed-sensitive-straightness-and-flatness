# -*- coding: utf-8 -*-
"""
Created on Tue May 14 12:31:52 2024

@author: tbates
"""

import os
import numpy as np
import tkinter as tk
import math
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from collections import deque
import gc
import sys
from datetime import datetime

sys.path.append(r"K:\10. Released Software\Systems Manufacturing Support\Shared")
#sys.path.append(r"C:\Users\tbates\Python\shared")
from Logger import TextLogger
from AerotechFormat import AerotechFormat

class aerotech_PDF():
    def __init__(self, test_type, st_serial, current_date, current_time, axis, stage_type, step_size, for_pos_fbk, units, comments, travel, oper, rounding, preload, **kwargs):
        self.test_type = test_type
        self.st_serial = st_serial
        self.current_date = current_date
        self.current_time = current_time
        self.axis = axis
        self.stage_type = stage_type
        self.step_size = step_size
        self.for_pos_fbk = for_pos_fbk
        self.units = units
        self.comments = comments
        self.travel = travel
        self.oper = oper
        self.rounding = rounding
        self.preload = preload
        
        # Establish kwargs
        self.forward = kwargs.get('forward', None)
        self.reverse = kwargs.get('reverse', None)
        self.forward_X = kwargs.get('forward_X', None)
        self.forward_Y = kwargs.get('forward_Y', None)
        self.reverse_X = kwargs.get('reverse_X', None)
        self.reverse_Y = kwargs.get('reverse_Y', None)
        self.rev_pos_fbk = kwargs.get('rev_pos_fbk', None)
        #self.for_rev = kwargs.get('for_rev', None)
        self.pk_pk = kwargs.get('pk_pk', None)
        self.pk_pk_X = kwargs.get('pk_pk_X', None)
        self.pk_pk_Y = kwargs.get('pk_pk_Y', None)
        self.dia = kwargs.get('dia', None)
        self.is_cal = kwargs.get('is_cal', None)
        self.rep = kwargs.get('rep', None)
        self.rep_X = kwargs.get('rep_X', None)
        self.rep_Y = kwargs.get('rep_Y', None)
        self.data = kwargs.get('data', None)
        self.sys_serial = kwargs.get('sys_serial', None)
        self.drive = kwargs.get('drive', None)
        self.start_pos = kwargs.get('start_pos', None)

        self.preload_units = 'oz-in'
        # Window for error messageboxes
        self.root = tk.Tk()
        self.root.withdraw()
    
    def planar_pdf(self):
        title_font = fm.FontProperties(family='Times New Roman', size=12, weight='bold')
        label_font = fm.FontProperties(family='Times New Roman', size=10, style='italic')
        #plt.rcParams.update({'font.size': 10})
        fig, axes = AerotechFormat.makeTemplate(num_plots=1)
        ax_logo, ax1, ax3, ax4, ax5 = axes  # Unpack all axes

        if self.units == 'mm':
            error_units = 'um'

        ax1.set_title(f'{self.test_type}', fontproperties=title_font)
        ax1.set_ylabel(f'Accuracy ({error_units})', fontproperties=label_font)
        ax1.set_xlabel('Position (mm)', fontproperties=label_font)
       
        ax1.plot(self.for_pos_fbk, self.forward, '-b', label='Accuracy', marker='o')
        ax1.legend(loc='upper right')

        # Get the size of each axis in inches
        ax2_width, ax3_height = ax3.get_position().size
        ax3_width, ax4_height = ax4.get_position().size
        ax4_width, ax5_height = ax5.get_position().size
    
        # Scale the font size based on the axis size
        font_size_ax3 = max(9, ax3_height * 40)
        font_size_ax4 = max(9, ax4_height * 40)
        font_size_ax5 = max(8, ax5_height * 40)
        
        #Results Text Box
        ax3.text(0.02,.7, f'Accuracy: {round(self.pk_pk,3)} {error_units}', color = 'black', size=font_size_ax3)  
        
        #Comments Text Box
        ax4.text(0.02, .7, 'Stage Serial Number: {}'.format(self.st_serial), color = 'black', size=font_size_ax4)
        ax4.text(0.02, .6, 'Stage: {}'.format(self.stage_type),color='black',size=font_size_ax4)
        ax4.text(0.02, .5, 'Orientation: {}'.format(self.axis),color='black',size=font_size_ax4)
        ax4.text(0.02, .4, 'Date: {} {}'.format(self.current_date,self.current_time), color = 'black', size=font_size_ax4)
        ax4.text(0.02, .3, 'Operator: {}'.format(self.oper), color = 'black', size=font_size_ax4)
        ax4.text(0.02, .2, 'Comments: {}'.format(self.comments), color = 'black', size = 10, verticalalignment = 'top')

        #Test Conditions Text Box
        degree_sign = u'\N{DEGREE SIGN}'
        ax5.text(.02, .7, 'Temperature: 23 {}C'.format(degree_sign), color = 'black', size=font_size_ax5)
        ax5.text(.02, .6, 'Step Size: {} {}'.format(round(self.step_size,6),self.units), color = 'black', size=font_size_ax5)
        ax5.text(.02, .5, 'Travel: {} {}'.format(round(self.travel,6), self.units), color = 'black', size=font_size_ax5)
        ax5.text(0.02,.4, 'Preload: {} {}'.format(self.preload,self.preload_units),color='black',font=font_size_ax5)

        self.set_file_paths(str(self.test_type), f'_{self.test_type}.pdf')

        # Save the figure and clean up
        fig.savefig(self.pdf_file_name, format='pdf')
        plt.close(fig)  # Close the figure to free up memory
        del fig, ax1, ax3, ax4, ax5  # Delete references to the figure and axes
        gc.collect()  # Explicitly call garbage collection to free memory
        
        self.planar_plotly()

    def planar_plotly(self):
        # This cell of the script will be used to generate a pdf in the AerotechFooter Format
        #global fig
        for attr in ['pk_pk']:
            setattr(self, attr, float(getattr(self, attr)))

        if self.units == 'mm':
            error_units = 'um'

        #Center data about zero for plotting
        mean_forward = np.mean(self.forward)
        
        forward = self.forward - mean_forward
        
        # Create the figure with subplots
        fig = make_subplots(
            rows=2, cols=3,
            row_heights=[1.5, 0.5],
            vertical_spacing=0.1,
            specs=[[{"type": "scatter", "colspan": 3}, None, None],
                   [{"type": "table"}, {"type": "table"}, {"type": "table"}]]
        )
        
        # Add image
        fig.add_layout_image(
            dict(
                source="AerotechLogo.png",
                xref="paper", yref="paper",
                x=0.2, y=0.4,
                sizex=0.2, sizey=0.2,
                xanchor="center", yanchor="top"
            )
        )

        # Accuracy plot
        accuracy_trace = go.Scatter(x=self.for_pos_fbk, y=forward, mode='lines+markers', name='Forward', marker=dict(color='blue'))
        fig.add_trace(accuracy_trace, row=1, col=1)

        fig.update_xaxes(title_text="Position (mm)", showline=True, linewidth=2, linecolor='black', ticks="outside", showgrid=False, zeroline=False, row=1, col=1)
        fig.update_yaxes(title_text=f"Accuracy ({error_units})", showline=True, linewidth=2, linecolor='black', ticks="outside", showgrid=False, zeroline=False, row=1, col=1)
        
        # Results Text Box
        results_text = ""
        results_text = f'Accuracy: {round(self.pk_pk, self.rounding)} {error_units}'
                    
        fig.add_trace(go.Table(
            header=dict(values=["Results"], align='left'),
            cells=dict(values=[results_text.split('<br>')], align='left')), row=2, col=1)
        
        # Comments Text Box
        comments = [
            ['Stage Serial Number', self.st_serial],
            ['Stage', self.stage_type],
            ['Orientation', self.axis],
            ['Date', f'{self.current_date} {self.current_time}'],
            ['Operator', self.oper],
            ['Comments', self.comments]
        ]
        comments_trace = go.Table(
            header=dict(values=["Field", "Value"], align="left"),
            cells=dict(values=[list(x) for x in zip(*comments)], align="left")
        )
        fig.add_trace(comments_trace, row=2, col=2)
    
        # Test Conditions Text Box
        pdf_cal = 'Calibrated' if self.is_cal else 'Uncalibrated'
        degree_sign = u'\N{DEGREE SIGN}'
        conditions = [
            ['Temperature', f'23 {degree_sign}C'],
            ['Calibration Status', pdf_cal],
            ['Step Size', f'{round(self.step_size, 6)} {self.units}'],
            ['Travel', f'{round(self.travel, 6)} {self.units}'],
            ['Preload', f'{self.preload} {self.preload_units}']
        ]
        conditions_trace = go.Table(
            header=dict(values=["Condition", "Value"], align="left"),
            cells=dict(values=[list(x) for x in zip(*conditions)], align="left")
        )
        fig.add_trace(conditions_trace, row=2, col=3)
        
# =============================================================================
#         # Results Text Box
#         results_text = ""
#         if self.test_type != "Bidirectional":
#             results_text = f'Accuracy: {self.pk_pk} microns'
#         else:
#             results_text = f'Accuracy: {self.pk_pk} microns<br>Repeat: {self.rep} microns'
#                 
#         fig.add_trace(go.Table(
#             header=dict(values=["Results"], align='left'),
#             cells=dict(values=[results_text.split('<br>')], align='left')), row=2, col=1)
# 
#         # Comments Text Box
#         comments_text = f'System Serial Number: {self.sys_serial}-{self.axis}<br>Stage Serial Number: {self.st_serial}<br>Stage: {self.stage_type}<br>Date: {self.current_date} {self.current_time}<br>Operator: {self.oper}<br>Comments: {self.comments}'
#         fig.add_trace(go.Table(
#             header=dict(values=["Comments"], align='left'),
#             cells=dict(values=[comments_text.split('<br>')], align='left')), row=2, col=2)
# 
#         # Test Conditions Text Box
#         degree_sign = u'\N{DEGREE SIGN}'
#         test_conditions_text = f'Temperature: {self.temp} {degree_sign}C<br>Step Size: {round(self.step_size, 6)} {self.units}<br>Travel: {round(self.travel, 6)} {self.units}<br>Start Position: {self.start_pos} {self.units}'
#         
#         fig.add_trace(go.Table(
#             header=dict(values=["Test Conditions"], align='left'),
#             cells=dict(values=[test_conditions_text.split('<br>')], align='left')), row=2, col=3)
# =============================================================================

        fig.update_layout(template='plotly_white',title_text="Aerotech PDF Report")

        html_output_file = f'{self.st_serial}-{self.axis}_{self.test_type}.html'
        # Save Plotly plot as HTML
        plotly_html_file = self.pdf_file_path + '/' + html_output_file
        fig.write_html(plotly_html_file)
        
        del fig  # Delete the figure to free up memory
        gc.collect()  # Explicitly call garbage collection to free memory
        
        self.reset_data()

    def set_file_paths(self, folder, file_suffix):
        self.start_path = 'O:/'  # Base path
        search_str = 'MA Flatness Test'  # Use the first 6 characters of the serial number
        self.folder_path = self.find_folder(self.start_path, search_str)
        
        # Extract the parent folder (MA Flatness Test directory)
        parent_folder = os.path.dirname(self.folder_path)
        
        # Create a new stage folder using stage_type under the parent folder
        stage_folder = os.path.join(parent_folder, self.stage_type)
        os.makedirs(stage_folder, exist_ok=True)
        
        # Create a timestamped folder - now using stage_folder instead of self.folder_path
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        self.pdf_file_path = os.path.join(stage_folder, 'Plots', f'{self.st_serial}-{self.axis}', folder, timestamp)
        os.makedirs(self.pdf_file_path, exist_ok=True)
        
        self.pdf_file_name = os.path.join(self.pdf_file_path, f'{self.st_serial}-{self.axis}{file_suffix}')

    def find_folder(self, base_path, search_str):
        try:
            # Use a queue for breadth-first search
            queue = deque([base_path])
            
            while queue:
                current_path = queue.popleft()
                
                try:
                    with os.scandir(current_path) as it:
                        for entry in it:
                            if entry.is_dir():  # Check if the entry is a directory
                                # Check if the search string is in the directory name
                                if search_str in entry.name:
                                    # Create new folder with serial number
                                    serial_folder = os.path.join(entry.path, self.st_serial)
                                    if not os.path.exists(serial_folder):
                                        os.makedirs(serial_folder)
                                    return serial_folder  # Return the new folder path instead
                                
                                # Add subdirectory to the queue for later checking
                                queue.append(entry.path)
                
                except PermissionError as e:
                    print(f"PermissionError accessing {current_path}: {e}")
                    continue
                except FileNotFoundError as e:
                    print(f"FileNotFoundError: {e}")
                    continue
                except Exception as e:
                    print(f"An unexpected error occurred at {current_path}: {e}")
                    continue

        except Exception as e:
            print(f"An error occurred in the main function: {e}")

        return None  # Return None if the folder isn't found
    
    def reset_data(self):
        """
        Reset data lists and other attributes to free memory after a test run.
        """
        self.forward = []
        self.reverse = []
        self.for_pos_fbk = []
        self.rev_pos_fbk = []
        # Clear other data lists or structures as necessary
        # Set to None or empty if appropriate
