from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QGridLayout,
    QGroupBox, QProgressBar, QPushButton, QTabWidget
)
from PyQt6.QtCore import Qt, pyqtSlot, QTimer
from PyQt6.QtGui import QPainter, QColor, QPen, QFont
import sys
import os

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from core.cpu_monitor_manager import CPUMonitorManager
from core.cpu_monitor import CPUMonitor


class CPUUsageChart(QWidget):
    """CPU使用率图表组件"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(200)
        self._data = []
        self._colors = [QColor(51, 153, 255)]  # 默认颜色
    
    def set_data(self, data, colors=None):
        """设置图表数据
        
        Args:
            data: 数据列表
            colors: 颜色列表
        """
        self._data = data
        if colors:
            self._colors = colors
        self.update()
    
    def paintEvent(self, event):
        """绘制图表"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        width = self.width()
        height = self.height()
        
        # 绘制背景
        painter.fillRect(0, 0, width, height, QColor(240, 240, 240))
        
        if not self._data:
            return
        
        # 绘制网格线
        pen = QPen(QColor(200, 200, 200), 1, Qt.PenStyle.SolidLine)
        painter.setPen(pen)
        
        # 绘制水平网格线
        for i in range(6):  # 0%, 20%, 40%, 60%, 80%, 100%
            y = height - (i * height / 5)
            painter.drawLine(0, int(y), width, int(y))
        
        # 绘制文本标签
        painter.setPen(QColor(100, 100, 100))
        font = painter.font()
        font.setPointSize(8)
        painter.setFont(font)
        
        for i in range(6):
            y = height - (i * height / 5)
            painter.drawText(5, int(y - 5), f"{i * 20}%")
        
        # 绘制数据线 - 调整数据处理逻辑
        if isinstance(self._data[0], (int, float)):
            # 单线数据绘制
            color = self._colors[0] if self._colors else QColor(51, 153, 255)
            self._draw_single_line(painter, self._data, width, height, color)
        elif isinstance(self._data[0], list):
            # 多线数据绘制（每个子列表代表一条线）
            for i, dataset in enumerate(self._data):
                color = self._colors[i] if i < len(self._colors) else QColor(51, 153, 255, 150)
                self._draw_single_line(painter, dataset, width, height, color, i)
    
    def _draw_single_line(self, painter, values, width, height, color, offset=0):
        """绘制单条数据线
        
        Args:
            painter: QPainter对象
            values: 值列表
            width: 宽度
            height: 高度
            color: 颜色
            offset: 偏移量（用于区分多线）
        """
        if not values:
            return
        
        # 设置线条颜色和样式
        pen = QPen(color, 2, Qt.PenStyle.SolidLine)
        painter.setPen(pen)
        
        # 计算数据点间距
        spacing = width / max(1, len(values) - 1)
        
        # 绘制数据点并连接
        prev_point = None
        for i, value in enumerate(values):
            # 限制值在0-100之间
            value = max(0, min(100, value))
            x = i * spacing + offset * 2  # 添加小偏移以区分多线
            y = height - (value * height / 100)
            
            # 如果有前一个点，绘制连接线
            if prev_point is not None:
                painter.drawLine(prev_point[0], prev_point[1], int(x), int(y))
            
            prev_point = (int(x), int(y))
        
        # 绘制最后一个数据点（作为参考）
        if prev_point is not None:
            painter.drawEllipse(prev_point[0] - 2, prev_point[1] - 2, 4, 4)


class CPUCoreWidget(QWidget):
    """CPU核心使用率显示组件"""
    
    def __init__(self, core_index):
        super().__init__()
        self.core_index = core_index
        self.init_ui()
    
    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout(self)
        
        # 核心标题
        self.core_label = QLabel(f"核心 {self.core_index + 1}")
        self.core_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.core_label)
        
        # 使用率进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setTextVisible(True)
        layout.addWidget(self.progress_bar)
        
        # 使用率标签
        self.usage_label = QLabel("0%")
        self.usage_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.usage_label)
    
    def update_usage(self, usage):
        """更新使用率显示
        
        Args:
            usage: 使用率百分比
        """
        usage = max(0, min(100, usage))
        self.progress_bar.setValue(int(usage))
        self.usage_label.setText(f"{usage:.1f}%")
        
        # 根据使用率设置颜色
        if usage > 80:
            self.progress_bar.setStyleSheet("QProgressBar { border: 1px solid #999999; border-radius: 5px; } QProgressBar::chunk { background-color: #ff0000; }")
        elif usage > 60:
            self.progress_bar.setStyleSheet("QProgressBar { border: 1px solid #999999; border-radius: 5px; } QProgressBar::chunk { background-color: #ff9900; }")
        else:
            self.progress_bar.setStyleSheet("QProgressBar { border: 1px solid #999999; border-radius: 5px; } QProgressBar::chunk { background-color: #00ff00; }")


class CPUMonitorWidget(QWidget):
    """CPU监控选项卡组件"""
    
    def __init__(self):
        super().__init__()
        self.cpu_monitor = CPUMonitor()
        self.cpu_monitor_manager = CPUMonitorManager()
        self.core_widgets = []
        self.init_ui()
        self.connect_signals()
        self.start_monitoring()
    
    def init_ui(self):
        """初始化UI"""
        main_layout = QVBoxLayout(self)
        
        # 创建选项卡
        self.tab_widget = QTabWidget()
        
        # 总体监控选项卡
        self.overview_tab = QWidget()
        self.init_overview_tab()
        
        # 核心详情选项卡
        self.cores_tab = QWidget()
        self.init_cores_tab()
        
        # 添加选项卡
        self.tab_widget.addTab(self.overview_tab, "总体概览")
        self.tab_widget.addTab(self.cores_tab, "核心详情")
        
        main_layout.addWidget(self.tab_widget)
        
        # 控制按钮
        control_layout = QHBoxLayout()
        
        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.clicked.connect(self.refresh_cpu_info)
        control_layout.addWidget(self.refresh_btn)
        
        self.clear_history_btn = QPushButton("清除历史")
        self.clear_history_btn.clicked.connect(self.clear_history)
        control_layout.addWidget(self.clear_history_btn)
        
        control_layout.addStretch()
        main_layout.addLayout(control_layout)
        
        # 刷新CPU信息
        self.refresh_cpu_info()
    
    def init_overview_tab(self):
        """初始化总体概览选项卡"""
        layout = QVBoxLayout(self.overview_tab)
        
        # 总体使用率区域
        overall_group = QGroupBox("总体CPU使用率")
        overall_layout = QVBoxLayout()
        
        # 总体使用率进度条
        self.overall_progress = QProgressBar()
        self.overall_progress.setRange(0, 100)
        self.overall_progress.setTextVisible(True)
        self.overall_progress.setStyleSheet("QProgressBar { border: 1px solid #999999; border-radius: 5px; } QProgressBar::chunk { background-color: #00ff00; }")
        overall_layout.addWidget(self.overall_progress)
        
        # 总体使用率标签
        self.overall_usage_label = QLabel("CPU使用率: 0%")
        self.overall_usage_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        font = self.overall_usage_label.font()
        font.setPointSize(14)
        font.setBold(True)
        self.overall_usage_label.setFont(font)
        overall_layout.addWidget(self.overall_usage_label)
        
        overall_group.setLayout(overall_layout)
        layout.addWidget(overall_group)
        
        # 服务器进程CPU使用率区域
        process_group = QGroupBox("服务器进程CPU使用率")
        process_layout = QVBoxLayout()
        
        # 进程使用率进度条
        self.process_progress = QProgressBar()
        self.process_progress.setRange(0, 100)
        self.process_progress.setTextVisible(True)
        self.process_progress.setStyleSheet("QProgressBar { border: 1px solid #999999; border-radius: 5px; } QProgressBar::chunk { background-color: #0000ff; }")
        process_layout.addWidget(self.process_progress)
        
        # 进程使用率标签
        self.process_usage_label = QLabel("服务器进程CPU使用率: 0%")
        self.process_usage_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        font = self.process_usage_label.font()
        font.setPointSize(14)
        font.setBold(True)
        self.process_usage_label.setFont(font)
        process_layout.addWidget(self.process_usage_label)
        
        # 进程信息标签
        self.process_info_label = QLabel("未监控进程")
        self.process_info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        process_layout.addWidget(self.process_info_label)
        
        process_group.setLayout(process_layout)
        layout.addWidget(process_group)
        
        # CPU信息区域
        info_group = QGroupBox("CPU信息")
        info_layout = QGridLayout()
        
        self.physical_cores_label = QLabel("物理核心数: 未知")
        self.logical_cores_label = QLabel("逻辑核心数: 未知")
        self.cpu_freq_label = QLabel("CPU频率: 未知")
        
        info_layout.addWidget(self.physical_cores_label, 0, 0)
        info_layout.addWidget(self.logical_cores_label, 0, 1)
        info_layout.addWidget(self.cpu_freq_label, 1, 0, 1, 2)
        
        info_group.setLayout(info_layout)
        layout.addWidget(info_group)
        
        # 总体使用率图表
        chart_group = QGroupBox("使用率历史趋势")
        chart_layout = QVBoxLayout()
        
        self.chart = CPUUsageChart()
        chart_layout.addWidget(self.chart)
        
        chart_group.setLayout(chart_layout)
        layout.addWidget(chart_group)
    
    def init_cores_tab(self):
        """初始化核心详情选项卡"""
        layout = QVBoxLayout(self.cores_tab)
        
        # 核心网格布局
        self.cores_layout = QGridLayout()
        
        # 核心使用率图表
        cores_chart_group = QGroupBox("各核心使用率趋势")
        cores_chart_layout = QVBoxLayout()
        
        self.cores_chart = CPUUsageChart()
        cores_chart_layout.addWidget(self.cores_chart)
        
        cores_chart_group.setLayout(cores_chart_layout)
        layout.addWidget(cores_chart_group)
        
        # 核心使用率进度条区域
        cores_group = QGroupBox("各核心使用率")
        cores_group.setLayout(self.cores_layout)
        layout.addWidget(cores_group)
    
    def connect_signals(self):
        """连接信号和槽"""
        self.cpu_monitor_manager.cpu_data_updated.connect(self.update_cpu_data)
        self.cpu_monitor_manager.process_cpu_data_updated.connect(self.update_process_cpu_data)
        self.cpu_monitor_manager.error_occurred.connect(self.handle_error)
    
    def start_monitoring(self):
        """开始监控CPU使用率"""
        self.cpu_monitor_manager.start_monitoring(interval=1.0)
    
    def stop_monitoring(self):
        """停止监控CPU使用率"""
        self.cpu_monitor_manager.stop_monitoring()
    
    @pyqtSlot(dict)
    def update_cpu_data(self, cpu_data):
        """更新CPU数据
        
        Args:
            cpu_data: CPU使用数据
        """
        try:
            # 更新总体使用率
            total_usage = cpu_data.get("total_usage", 0)
            self.overall_progress.setValue(int(total_usage))
            self.overall_usage_label.setText(f"CPU使用率: {total_usage:.1f}%")
            
            # 根据总体使用率设置颜色
            if total_usage > 80:
                self.overall_progress.setStyleSheet("QProgressBar { border: 1px solid #999999; border-radius: 5px; } QProgressBar::chunk { background-color: #ff0000; }")
            elif total_usage > 60:
                self.overall_progress.setStyleSheet("QProgressBar { border: 1px solid #999999; border-radius: 5px; } QProgressBar::chunk { background-color: #ff9900; }")
            else:
                self.overall_progress.setStyleSheet("QProgressBar { border: 1px solid #999999; border-radius: 5px; } QProgressBar::chunk { background-color: #00ff00; }")
            
            # 更新各核心使用率
            per_core_usage = cpu_data.get("per_core_usage", [])
            self._update_core_widgets(per_core_usage)
            
            # 更新图表
            history_data = cpu_data.get("total_usage_history", [])
            self.chart.set_data(history_data)
            
            # 更新核心图表
            per_core_history = cpu_data.get("per_core_usage_history", [])
            if per_core_history and len(per_core_history) > 0:
                # 为每个核心生成不同的颜色
                colors = []
                for i in range(len(per_core_usage)):
                    # 生成彩虹色
                    hue = i / max(1, len(per_core_usage))
                    colors.append(QColor.fromHsvF(hue, 0.8, 0.9))
                
                # 转置数据，使每个子列表代表一个时间点的所有核心数据
                if len(per_core_history) > 0:
                    transposed_data = list(map(list, zip(*per_core_history)))
                    self.cores_chart.set_data(transposed_data, colors)
                    
        except Exception as e:
            print(f"更新CPU数据时出错: {e}")
    
    def _update_core_widgets(self, per_core_usage):
        """更新核心使用率显示组件
        
        Args:
            per_core_usage: 各核心使用率列表
        """
        # 检查是否需要创建新的核心组件
        if len(self.core_widgets) < len(per_core_usage):
            # 移除现有组件
            for widget in self.core_widgets:
                widget.deleteLater()
            self.core_widgets.clear()
            
            # 创建新组件
            for i in range(len(per_core_usage)):
                core_widget = CPUCoreWidget(i)
                self.core_widgets.append(core_widget)
                
                # 计算网格位置（每行最多4个）
                row = i // 4
                col = i % 4
                self.cores_layout.addWidget(core_widget, row, col)
        
        # 更新组件数据
        for i, usage in enumerate(per_core_usage):
            if i < len(self.core_widgets):
                self.core_widgets[i].update_usage(usage)
    
    @pyqtSlot(dict)
    def update_process_cpu_data(self, process_cpu_data):
        """更新进程CPU数据
        
        Args:
            process_cpu_data: 进程CPU使用数据
        """
        try:
            if process_cpu_data.get("success", False):
                # 更新进程使用率
                process_usage = process_cpu_data.get("process_usage", 0)
                
                # 确保进程使用率不会超过总CPU使用率的合理值（防止归一化问题）
                process_usage = min(process_usage, 100.0)
                
                self.process_progress.setValue(int(process_usage))
                self.process_usage_label.setText(f"服务器进程CPU使用率: {process_usage:.1f}%")
                
                # 更新进程信息
                process_name = process_cpu_data.get("process_name", "未知进程")
                process_id = process_cpu_data.get("pid", "未知")
                self.process_info_label.setText(f"进程: {process_name} (PID: {process_id})")
                
                # 根据进程使用率设置颜色
                if process_usage > 80:
                    self.process_progress.setStyleSheet("QProgressBar { border: 1px solid #999999; border-radius: 5px; } QProgressBar::chunk { background-color: #ff0000; }")
                elif process_usage > 60:
                    self.process_progress.setStyleSheet("QProgressBar { border: 1px solid #999999; border-radius: 5px; } QProgressBar::chunk { background-color: #ff9900; }")
                else:
                    self.process_progress.setStyleSheet("QProgressBar { border: 1px solid #999999; border-radius: 5px; } QProgressBar::chunk { background-color: #0000ff; }")
            else:
                # 如果没有成功获取数据，重置显示
                self.process_progress.setValue(0)
                self.process_usage_label.setText("服务器进程CPU使用率: 0%")
                self.process_info_label.setText("无法获取进程数据")
                
        except Exception as e:
            print(f"更新进程CPU数据时出错: {e}")
            # 出错时确保显示正确的空状态
            self.process_progress.setValue(0)
            self.process_usage_label.setText("服务器进程CPU使用率: 0%")
            self.process_info_label.setText("无法获取进程数据")
    
    @pyqtSlot(str)
    def handle_error(self, error_message):
        """处理错误
        
        Args:
            error_message: 错误信息
        """
        print(f"CPU监控错误: {error_message}")
    
    def refresh_cpu_info(self):
        """刷新CPU信息"""
        try:
            # 获取CPU信息
            cpu_info = self.cpu_monitor.get_cpu_info()
            
            if cpu_info.get("success", False):
                physical_cores = cpu_info.get("physical_cores", 0)
                logical_cores = cpu_info.get("logical_cores", 0)
                cpu_freq = cpu_info.get("cpu_freq")
                
                self.physical_cores_label.setText(f"物理核心数: {physical_cores}")
                self.logical_cores_label.setText(f"逻辑核心数: {logical_cores}")
                
                if cpu_freq:
                    current_freq = cpu_freq.get("current", 0)
                    max_freq = cpu_freq.get("max", 0)
                    self.cpu_freq_label.setText(f"CPU频率: {current_freq:.2f} GHz / {max_freq:.2f} GHz")
                else:
                    self.cpu_freq_label.setText("CPU频率: 未知")
                    
        except Exception as e:
            print(f"刷新CPU信息时出错: {e}")
    
    def clear_history(self):
        """清除历史数据"""
        self.cpu_monitor_manager.clear_history()
    
    def reset_process_monitoring(self):
        """重置进程监控显示，当服务器停止时调用"""
        # 清除进程信息显示
        self.process_progress.setValue(0)
        self.process_usage_label.setText("服务器进程CPU使用率: 0%")
        self.process_info_label.setText("未监控进程")
        # 重置进度条样式
        self.process_progress.setStyleSheet("QProgressBar { border: 1px solid #999999; border-radius: 5px; } QProgressBar::chunk { background-color: #0000ff; }")
        
    def closeEvent(self, event):
        """关闭事件，停止监控"""
        self.stop_monitoring()
        event.accept()
