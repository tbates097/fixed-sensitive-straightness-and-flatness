import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.style as style
import numpy as np

class PlotManager:
    def __init__(self, window, plot_frame):
        """Initialize plot manager with window and frame"""
        self.window = window
        self.plot_frame = plot_frame
        
        # Configure plot frame grid
        self.plot_frame.grid_rowconfigure(0, weight=1)
        self.plot_frame.grid_columnconfigure(0, weight=1)
        
        # Color settings (without global style)
        self.colors = {
            'background': '#FFFFFF',  # White background
            'text': '#2D2D2D',
            'grid': '#E1E1E1',
            'raw': '#1E88E5',
            'detrended': '#43A047'
        }
        
        # Font settings
        self.fonts = {
            'title': {'family': 'Segoe UI', 'size': 14, 'weight': 'bold'},
            'label': {'family': 'Segoe UI', 'size': 12},
            'tick': {'family': 'Segoe UI', 'size': 10}
        }
        
        # Initialize plot elements
        self.fig = None
        self.ax1 = None
        self.ax2 = None
        self.canvas = None
        self.raw_line = None
        self.detrended_line = None
        
    def setup_plot(self, axis_name):
        """Set up the plot with two subplots"""
        # Reset to default style
        plt.style.use('default')
        
        # Get frame dimensions
        width = self.plot_frame.winfo_width()
        height = self.plot_frame.winfo_height()
        dpi = self.window.winfo_fpixels('1i')  # Get actual screen DPI
        
        # Create figure with proper dimensions
        self.fig = plt.figure(figsize=(width/dpi, height/dpi), dpi=dpi, facecolor=self.colors['background'])
        
        # Create subplots with appropriate spacing
        self.ax1 = self.fig.add_subplot(211)
        self.ax2 = self.fig.add_subplot(212)
        
        # Configure aesthetics for both axes
        for ax in [self.ax1, self.ax2]:
            ax.set_facecolor(self.colors['background'])
            ax.grid(True, linestyle='--', alpha=0.7, color=self.colors['grid'])
            ax.spines['top'].set_visible(False)
            ax.spines['right'].set_visible(False)
            ax.spines['left'].set_color(self.colors['grid'])
            ax.spines['bottom'].set_color(self.colors['grid'])
            ax.tick_params(colors=self.colors['text'])
            
        # Set labels
        self.ax1.set_title(f'{axis_name} Raw Data', fontdict=self.fonts['title'], color=self.colors['text'])
        self.ax2.set_title(f'{axis_name} Detrended Data', fontdict=self.fonts['title'], color=self.colors['text'])
        
        for ax in [self.ax1, self.ax2]:
            ax.set_xlabel('Position', fontdict=self.fonts['label'], color=self.colors['text'])
            ax.set_ylabel('Measurement', fontdict=self.fonts['label'], color=self.colors['text'])
            
        # Initialize lines
        self.raw_line, = self.ax1.plot([], [], 
            color=self.colors['raw'],
            linewidth=2,
            marker='o',
            markersize=6,
            label='Raw Data'
        )
        
        self.detrended_line, = self.ax2.plot([], [], 
            color=self.colors['detrended'],
            linewidth=2,
            marker='o',
            markersize=6,
            label='Detrended Data'
        )
        
        # Add legends
        for ax in [self.ax1, self.ax2]:
            ax.legend(loc='upper right',
                frameon=True,
                fancybox=True,
                shadow=True,
                prop={'family': 'Segoe UI', 'size': 10}
            )
            
        # Create canvas and make it fill the frame
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.plot_frame)
        self.canvas.get_tk_widget().grid(row=0, column=0, sticky='nsew')
        
        # Adjust layout with proper spacing
        self.fig.subplots_adjust(left=0.1, right=0.95, top=0.95, bottom=0.1, hspace=0.3)
        
    def update_plot(self, positions, raw_data, detrended_data):
        """Update both plots with new data"""
        if not self.fig:
            return
            
        # Update raw data plot
        self.raw_line.set_data(positions, raw_data)
        self.ax1.relim()
        self.ax1.autoscale_view()
        
        # Update detrended data plot
        self.detrended_line.set_data(positions, detrended_data)
        self.ax2.relim()
        self.ax2.autoscale_view()
        
        # Redraw canvas
        self.canvas.draw_idle()
        
    def stop(self):
        """Clean up plot resources"""
        if self.fig:
            plt.close(self.fig)
            self.fig = None
            self.ax1 = None
            self.ax2 = None
            self.raw_line = None
            self.detrended_line = None
            
        if self.canvas:
            self.canvas.get_tk_widget().destroy()
            self.canvas = None
            
        # Reset to default style
        plt.style.use('default') 