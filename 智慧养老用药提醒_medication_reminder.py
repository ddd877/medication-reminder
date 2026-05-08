import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime, timedelta
import json
import os
import threading
import time
from plyer import notification


# ==================== 数据模型类 ====================

class Medication:
    """
    药物信息类
    用于存储和管理单个药物的信息
    """
    
    def __init__(self, med_id, name, dosage, unit, frequency, times, note=""):
        """
        初始化药物对象
        
        Args:
            med_id: 药物唯一标识符
            name: 药物名称
            dosage: 单次剂量
            unit: 剂量单位（如：片、粒、ml）
            frequency: 服药频率（daily/weekly/custom）
            times: 服药时间列表，格式为 ["HH:MM", ...]
            note: 备注信息
        """
        self.med_id = med_id
        self.name = name
        self.dosage = dosage
        self.unit = unit
        self.frequency = frequency
        self.times = times  # 格式: ["08:00", "12:00", "20:00"]
        self.note = note
        self.is_active = True  # 是否启用提醒
        self.created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    def to_dict(self):
        """将药物对象转换为字典，用于数据存储"""
        return {
            "med_id": self.med_id,
            "name": self.name,
            "dosage": self.dosage,
            "unit": self.unit,
            "frequency": self.frequency,
            "times": self.times,
            "note": self.note,
            "is_active": self.is_active,
            "created_at": self.created_at
        }
    
    @classmethod
    def from_dict(cls, data):
        """从字典创建药物对象"""
        med = cls(
            data["med_id"],
            data["name"],
            data["dosage"],
            data["unit"],
            data["frequency"],
            data["times"],
            data.get("note", "")
        )
        med.is_active = data.get("is_active", True)
        med.created_at = data.get("created_at", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        return med
    
    def __str__(self):
        """返回药物的字符串表示"""
        return f"{self.name} - {self.dosage}{self.unit}"


class MedicationRecord:
    """
    用药记录类
    用于记录每次服药的实际情况
    """
    
    # 用药状态常量
    STATUS_TAKEN = "已服用"
    STATUS_MISSED = "未服用"
    STATUS_PENDING = "待服用"
    
    def __init__(self, record_id, med_id, med_name, scheduled_time, actual_time=None, status=None, note=""):
        """
        初始化用药记录
        
        Args:
            record_id: 记录唯一标识
            med_id: 药物ID
            med_name: 药物名称
            scheduled_time: 计划服药时间
            actual_time: 实际服药时间
            status: 状态（已服用/未服用/待服用）
            note: 备注
        """
        self.record_id = record_id
        self.med_id = med_id
        self.med_name = med_name
        self.scheduled_time = scheduled_time  # 格式: "YYYY-MM-DD HH:MM"
        self.actual_time = actual_time
        self.status = status if status else self.STATUS_PENDING
        self.note = note
        self.created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    def mark_taken(self, note=""):
        """标记为已服用"""
        self.status = self.STATUS_TAKEN
        self.actual_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.note = note
    
    def mark_missed(self, note=""):
        """标记为未服用"""
        self.status = self.STATUS_MISSED
        self.actual_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.note = note
    
    def to_dict(self):
        """转换为字典"""
        return {
            "record_id": self.record_id,
            "med_id": self.med_id,
            "med_name": self.med_name,
            "scheduled_time": self.scheduled_time,
            "actual_time": self.actual_time,
            "status": self.status,
            "note": self.note,
            "created_at": self.created_at
        }
    
    @classmethod
    def from_dict(cls, data):
        """从字典创建记录"""
        return cls(
            data["record_id"],
            data["med_id"],
            data["med_name"],
            data["scheduled_time"],
            data.get("actual_time"),
            data.get("status", cls.STATUS_PENDING),
            data.get("note", "")
        )


# ==================== 数据存储类 ====================

class DataStorage:
    """
    数据存储类
    负责药物信息和用药记录的持久化存储
    使用JSON文件格式存储数据
    """
    
    def __init__(self, data_dir="data"):
        """
        初始化数据存储
        
        Args:
            data_dir: 数据存储目录
        """
        self.data_dir = data_dir
        self.medications_file = os.path.join(data_dir, "medications.json")
        self.records_file = os.path.join(data_dir, "records.json")
        self._ensure_data_dir()
    
    def _ensure_data_dir(self):
        """确保数据目录存在"""
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)
    
    def load_medications(self):
        """从文件加载药物列表"""
        try:
            if os.path.exists(self.medications_file):
                with open(self.medications_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return [Medication.from_dict(m) for m in data]
        except Exception as e:
            print(f"加载药物数据失败: {e}")
        return []
    
    def save_medications(self, medications):
        """保存药物列表到文件"""
        try:
            with open(self.medications_file, 'w', encoding='utf-8') as f:
                data = [m.to_dict() for m in medications]
                json.dump(data, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"保存药物数据失败: {e}")
            return False
    
    def load_records(self):
        """从文件加载用药记录"""
        try:
            if os.path.exists(self.records_file):
                with open(self.records_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return [MedicationRecord.from_dict(r) for r in data]
        except Exception as e:
            print(f"加载用药记录失败: {e}")
        return []
    
    def save_records(self, records):
        """保存用药记录到文件"""
        try:
            with open(self.records_file, 'w', encoding='utf-8') as f:
                data = [r.to_dict() for r in records]
                json.dump(data, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"保存用药记录失败: {e}")
            return False


# ==================== 业务逻辑类 ====================

class MedicationManager:
    """
    药物管理类
    核心业务逻辑类，负责药物信息的增删改查
    """
    
    def __init__(self, storage):
        """
        初始化药物管理器
        
        Args:
            storage: DataStorage实例
        """
        self.storage = storage
        self.medications = []
        self.next_med_id = 1
        self._load_data()
    
    def _load_data(self):
        """从存储加载数据"""
        self.medications = self.storage.load_medications()
        if self.medications:
            self.next_med_id = max(int(m.med_id) for m in self.medications) + 1
        else:
            self.next_med_id = 1
    
    def _save_data(self):
        """保存数据到存储"""
        self.storage.save_medications(self.medications)
    
    def add_medication(self, name, dosage, unit, frequency, times, note=""):
        """
        添加新药物
        
        Args:
            name: 药物名称
            dosage: 剂量
            unit: 单位
            frequency: 频率
            times: 时间列表
            note: 备注
            
        Returns:
            添加的药物对象
        """
        med = Medication(
            str(self.next_med_id),
            name, dosage, unit, frequency, times, note
        )
        self.medications.append(med)
        self.next_med_id += 1
        self._save_data()
        return med
    
    def update_medication(self, med_id, **kwargs):
        """
        更新药物信息
        
        Args:
            med_id: 药物ID
            **kwargs: 要更新的字段
            
        Returns:
            更新成功返回True，否则返回False
        """
        for med in self.medications:
            if med.med_id == med_id:
                for key, value in kwargs.items():
                    if hasattr(med, key):
                        setattr(med, key, value)
                self._save_data()
                return True
        return False
    
    def delete_medication(self, med_id):
        """
        删除药物
        
        Args:
            med_id: 药物ID
            
        Returns:
            删除成功返回True，否则返回False
        """
        for i, med in enumerate(self.medications):
            if med.med_id == med_id:
                self.medications.pop(i)
                self._save_data()
                return True
        return False
    
    def get_medication(self, med_id):
        """根据ID获取药物"""
        for med in self.medications:
            if med.med_id == med_id:
                return med
        return None
    
    def get_all_medications(self):
        """获取所有药物"""
        return self.medications.copy()
    
    def get_active_medications(self):
        """获取所有启用的药物"""
        return [m for m in self.medications if m.is_active]
    
    def search_medications(self, keyword):
        """
        搜索药物
        
        Args:
            keyword: 搜索关键词
            
        Returns:
            匹配的药物列表
        """
        keyword = keyword.lower()
        results = []
        for med in self.medications:
            if (keyword in med.name.lower() or 
                keyword in med.note.lower() or
                keyword in str(med.dosage)):
                results.append(med)
        return results


class ReminderManager:
    """
    提醒管理类
    负责定时检查并触发用药提醒
    """
    
    def __init__(self, medication_manager, record_manager):
        """
        初始化提醒管理器
        
        Args:
            medication_manager: MedicationManager实例
            record_manager: RecordManager实例
        """
        self.med_manager = medication_manager
        self.record_manager = record_manager
        self.is_running = False
        self.check_interval = 30  # 检查间隔（秒）
        self.last_check_times = {}  # 记录上次提醒的时间，避免重复提醒
    
    def start(self):
        """启动提醒服务"""
        self.is_running = True
        self._run_checker()
    
    def stop(self):
        """停止提醒服务"""
        self.is_running = False
    
    def _run_checker(self):
        """运行检查线程"""
        def check_loop():
            while self.is_running:
                self._check_reminders()
                time.sleep(self.check_interval)
        
        thread = threading.Thread(target=check_loop, daemon=True)
        thread.start()
    
    def _check_reminders(self):
        """检查是否需要提醒"""
        now = datetime.now()
        current_time = now.strftime("%H:%M")
        current_date = now.strftime("%Y-%m-%d")
        
        # 获取当前时间分钟数，用于精确匹配
        current_minute = now.hour * 60 + now.minute
        
        for med in self.med_manager.get_active_medications():
            for time_str in med.times:
                # 解析计划时间
                try:
                    hour, minute = map(int, time_str.split(':'))
                    scheduled_minute = hour * 60 + minute
                except:
                    continue
                
                # 检查是否到了服药时间（允许1分钟内的误差）
                if abs(current_minute - scheduled_minute) <= 1:
                    reminder_key = f"{med.med_id}_{current_date}_{time_str}"
                    
                    # 避免重复提醒
                    if reminder_key not in self.last_check_times:
                        self.last_check_times[reminder_key] = now
                        self._send_notification(med, time_str)
                        self._create_pending_record(med, current_date, time_str)
                
                # 清理过期的提醒记录（只保留最近24小时）
                self._cleanup_old_records()
    
    def _send_notification(self, med, time_str):
        """
        发送系统通知
        
        Args:
            med: 药物对象
            time_str: 计划时间字符串
        """
        try:
            title = "⏰ 用药提醒"
            message = f"该服药了！\n{med.name}\n剂量: {med.dosage}{med.unit}\n时间: {time_str}"
            notification.notify(
                title=title,
                message=message,
                timeout=30,
                app_icon=None
            )
        except Exception as e:
            print(f"发送通知失败: {e}")
    
    def _create_pending_record(self, med, date, time_str):
        """创建待服药的记录"""
        scheduled_time = f"{date} {time_str}"
        record_id = f"{med.med_id}_{date.replace('-', '')}_{time_str.replace(':', '')}"
        
        # 检查记录是否已存在
        existing = self.record_manager.get_record_by_id(record_id)
        if not existing:
            record = MedicationRecord(
                record_id, med.med_id, med.name, scheduled_time
            )
            self.record_manager.add_record(record)
    
    def _cleanup_old_records(self):
        """清理过期的提醒记录（保留最近7天）"""
        cutoff_date = datetime.now() - timedelta(days=7)
        self.record_manager.delete_old_records(cutoff_date.strftime("%Y-%m-%d"))


class RecordManager:
    """
    用药记录管理类
    负责管理所有用药记录
    """
    
    def __init__(self, storage):
        """
        初始化记录管理器
        
        Args:
            storage: DataStorage实例
        """
        self.storage = storage
        self.records = []
        self._load_data()
    
    def _load_data(self):
        """从存储加载数据"""
        self.records = self.storage.load_records()
    
    def _save_data(self):
        """保存数据到存储"""
        self.storage.save_records(self.records)
    
    def add_record(self, record):
        """添加用药记录"""
        self.records.append(record)
        self._save_data()
    
    def update_record(self, record_id, **kwargs):
        """更新记录"""
        for record in self.records:
            if record.record_id == record_id:
                for key, value in kwargs.items():
                    if hasattr(record, key):
                        setattr(record, key, value)
                self._save_data()
                return True
        return False
    
    def get_record_by_id(self, record_id):
        """根据ID获取记录"""
        for record in self.records:
            if record.record_id == record_id:
                return record
        return None
    
    def get_records_by_med(self, med_id):
        """获取某药物的所有记录"""
        return [r for r in self.records if r.med_id == med_id]
    
    def get_records_by_date(self, date_str):
        """
        获取某日期的所有记录
        
        Args:
            date_str: 日期字符串，格式 YYYY-MM-DD
            
        Returns:
            该日期的记录列表
        """
        return [r for r in self.records if date_str in r.scheduled_time]
    
    def get_recent_records(self, days=7):
        """获取最近N天的记录"""
        cutoff = datetime.now() - timedelta(days=days)
        results = []
        for record in self.records:
            try:
                record_date = datetime.strptime(
                    record.scheduled_time.split()[0], "%Y-%m-%d"
                )
                if record_date >= cutoff:
                    results.append(record)
            except:
                continue
        return results
    
    def get_statistics(self, days=30):
        """
        获取用药统计信息
        
        Args:
            days: 统计的天数
            
        Returns:
            包含统计信息的字典
        """
        records = self.get_recent_records(days)
        
        total = len(records)
        taken = sum(1 for r in records if r.status == MedicationRecord.STATUS_TAKEN)
        missed = sum(1 for r in records if r.status == MedicationRecord.STATUS_MISSED)
        pending = sum(1 for r in records if r.status == MedicationRecord.STATUS_PENDING)
        
        adherence_rate = (taken / total * 100) if total > 0 else 0
        
        return {
            "total": total,
            "taken": taken,
            "missed": missed,
            "pending": pending,
            "adherence_rate": adherence_rate,
            "period_days": days
        }
    
    def delete_old_records(self, before_date):
        """删除指定日期之前的记录"""
        original_len = len(self.records)
        self.records = [
            r for r in self.records 
            if r.scheduled_time.split()[0] >= before_date
        ]
        if len(self.records) != original_len:
            self._save_data()


# ==================== 图形界面类 ====================

class MedicationReminderApp:
    """
    老年人用药提醒系统 - 主应用程序类
    提供图形化用户界面
    """
    
    # 应用程序配置
    APP_TITLE = "智慧养老 - 用药提醒系统"
    APP_GEOMETRY = "1000x700"
    
    def __init__(self):
        """初始化应用程序"""
        # 初始化数据层
        self.storage = DataStorage()
        self.med_manager = MedicationManager(self.storage)
        self.record_manager = RecordManager(self.storage)
        self.reminder_manager = ReminderManager(
            self.med_manager, self.record_manager
        )
        
        # 创建主窗口
        self.root = tk.Tk()
        self.root.title(self.APP_TITLE)
        self.root.geometry(self.APP_GEOMETRY)
        self.root.resizable(True, True)
        
        # 设置样式
        self._setup_styles()
        
        # 创建界面
        self._create_widgets()
        
        # 启动提醒服务
        self.reminder_manager.start()
        
        # 刷新界面数据
        self._refresh_medications()
        self._refresh_records()
        
        # 启动定时刷新
        self._start_auto_refresh()
    
    def _setup_styles(self):
        """配置界面样式"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # 配置按钮样式
        style.configure('Primary.TButton', font=('微软雅黑', 10, 'bold'))
        style.configure('Danger.TButton', font=('微软雅黑', 10))
        
        # 配置标签样式
        style.configure('Title.TLabel', font=('微软雅黑', 16, 'bold'))
        style.configure('Subtitle.TLabel', font=('微软雅黑', 12))
    
    def _create_widgets(self):
        """创建界面组件"""
        # 创建主容器
        main_container = ttk.Frame(self.root, padding="10")
        main_container.pack(fill=tk.BOTH, expand=True)
        
        # 创建标题栏
        self._create_header(main_container)
        
        # 创建标签页
        self.notebook = ttk.Notebook(main_container)
        self.notebook.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # 添加各个功能页面
        self._create_medication_tab()
        self._create_record_tab()
        self._create_statistics_tab()
        self._create_about_tab()
    
    def _create_header(self, parent):
        """创建标题栏"""
        header_frame = ttk.Frame(parent)
        header_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 标题
        title_label = ttk.Label(
            header_frame, 
            text="💊 老年人用药提醒系统",
            style='Title.TLabel'
        )
        title_label.pack(side=tk.LEFT)
        
        # 当前时间
        self.time_label = ttk.Label(header_frame, text="", font=('微软雅黑', 10))
        self.time_label.pack(side=tk.RIGHT)
        self._update_time()
    
    def _update_time(self):
        """更新当前时间显示"""
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.time_label.config(text=current_time)
        self.root.after(1000, self._update_time)
    
    def _create_medication_tab(self):
        """创建药物管理页面"""
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="药物管理")
        
        # 左侧：药物列表
        left_frame = ttk.Frame(tab)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        # 列表标题和搜索框
        list_header = ttk.Frame(left_frame)
        list_header.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Label(list_header, text="药物列表", style='Subtitle.TLabel').pack(side=tk.LEFT)
        
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(list_header, textvariable=self.search_var, width=20)
        search_entry.pack(side=tk.RIGHT)
        search_entry.bind('<Return>', lambda e: self._on_search_medication())
        
        ttk.Button(list_header, text="搜索", command=self._on_search_medication).pack(side=tk.RIGHT, padx=5)
        
        # 药物列表框
        list_frame = ttk.Frame(left_frame)
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建Treeview
        columns = ('ID', '名称', '剂量', '时间', '状态')
        self.med_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=15)
        
        # 设置列
        self.med_tree.heading('ID', text='ID')
        self.med_tree.heading('名称', text='药物名称')
        self.med_tree.heading('剂量', text='剂量')
        self.med_tree.heading('时间', text='服药时间')
        self.med_tree.heading('状态', text='提醒状态')
        
        self.med_tree.column('ID', width=50)
        self.med_tree.column('名称', width=120)
        self.med_tree.column('剂量', width=80)
        self.med_tree.column('时间', width=120)
        self.med_tree.column('状态', width=80)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.med_tree.yview)
        self.med_tree.configure(yscrollcommand=scrollbar.set)
        
        self.med_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 绑定选中事件
        self.med_tree.bind('<<TreeviewSelect>>', self._on_medication_selected)
        
        # 右侧：操作面板
        right_frame = ttk.LabelFrame(tab, text="操作面板", padding="10")
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH)
        
        # 按钮组
        btn_frame = ttk.Frame(right_frame)
        btn_frame.pack(fill=tk.X, pady=5)
        
        ttk.Button(btn_frame, text="添加药物", command=self._on_add_medication, 
                  style='Primary.TButton').pack(fill=tk.X, pady=2)
        ttk.Button(btn_frame, text="修改药物", command=self._on_edit_medication).pack(fill=tk.X, pady=2)
        ttk.Button(btn_frame, text="删除药物", command=self._on_delete_medication,
                  style='Danger.TButton').pack(fill=tk.X, pady=2)
        ttk.Button(btn_frame, text="启用/禁用提醒", command=self._on_toggle_reminder).pack(fill=tk.X, pady=2)
        ttk.Button(btn_frame, text="刷新列表", command=self._refresh_medications).pack(fill=tk.X, pady=2)
        
        # 详情面板
        detail_frame = ttk.LabelFrame(right_frame, text="药物详情", padding="10")
        detail_frame.pack(fill=tk.BOTH, expand=True, pady=(20, 0))
        
        self.med_detail_text = tk.Text(detail_frame, height=15, width=35, wrap=tk.WORD)
        self.med_detail_text.pack(fill=tk.BOTH, expand=True)
        
        # 药物管理页面按钮
        med_btn_frame = ttk.Frame(left_frame)
        med_btn_frame.pack(fill=tk.X, pady=5)
        
        ttk.Button(med_btn_frame, text="刷新", command=self._refresh_medications).pack(side=tk.LEFT, padx=2)
        ttk.Button(med_btn_frame, text="显示全部", command=self._show_all_medications).pack(side=tk.LEFT, padx=2)
    
    def _create_record_tab(self):
        """创建用药记录页面"""
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="用药记录")
        
        # 顶部：日期选择
        top_frame = ttk.Frame(tab)
        top_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(top_frame, text="选择日期:").pack(side=tk.LEFT)
        
        self.record_date_var = tk.StringVar()
        date_entry = ttk.Entry(top_frame, textvariable=self.record_date_var, width=12)
        date_entry.pack(side=tk.LEFT, padx=5)
        date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))
        
        ttk.Button(top_frame, text="查询", command=self._query_records_by_date).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_frame, text="今日记录", command=lambda: self._query_records_by_date(datetime.now().strftime("%Y-%m-%d"))).pack(side=tk.LEFT)
        
        # 记录列表
        list_frame = ttk.Frame(tab)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        columns = ('ID', '药物', '计划时间', '实际时间', '状态', '备注')
        self.record_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=18)
        
        self.record_tree.heading('ID', text='记录ID')
        self.record_tree.heading('药物', text='药物名称')
        self.record_tree.heading('计划时间', text='计划时间')
        self.record_tree.heading('实际时间', text='实际时间')
        self.record_tree.heading('状态', text='状态')
        self.record_tree.heading('备注', text='备注')
        
        self.record_tree.column('ID', width=80)
        self.record_tree.column('药物', width=100)
        self.record_tree.column('计划时间', width=130)
        self.record_tree.column('实际时间', width=130)
        self.record_tree.column('状态', width=80)
        self.record_tree.column('备注', width=150)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.record_tree.yview)
        self.record_tree.configure(yscrollcommand=scrollbar.set)
        
        self.record_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 操作按钮
        btn_frame = ttk.Frame(tab)
        btn_frame.pack(fill=tk.X, pady=5)
        
        ttk.Button(btn_frame, text="标记已服用", command=self._mark_taken,
                  style='Primary.TButton').pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="标记未服用", command=self._mark_missed).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="刷新记录", command=self._refresh_records).pack(side=tk.LEFT, padx=5)
        
        # 绑定选中事件
        self.record_tree.bind('<<TreeviewSelect>>', self._on_record_selected)
    
    def _create_statistics_tab(self):
        """创建统计页面"""
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="用药统计")
        
        # 顶部控制
        top_frame = ttk.Frame(tab)
        top_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(top_frame, text="统计周期(天):").pack(side=tk.LEFT)
        
        self.stats_days_var = tk.IntVar(value=7)
        ttk.Spinbox(top_frame, from_=1, to=90, textvariable=self.stats_days_var, 
                   width=5).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_frame, text="刷新统计", command=self._refresh_statistics).pack(side=tk.LEFT)
        
        # 统计信息显示
        info_frame = ttk.LabelFrame(tab, text="统计概览", padding="20")
        info_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 创建统计卡片
        self.stats_labels = {}
        stats_items = [
            ('total', '总记录数', '📋'),
            ('taken', '已服用', '✅'),
            ('missed', '未服用', '❌'),
            ('pending', '待服用', '⏳'),
            ('adherence_rate', '服药依从率', '📊')
        ]
        
        for key, text, icon in stats_items:
            card = ttk.Frame(info_frame, relief=tk.RIDGE, borderwidth=2)
            card.pack(fill=tk.X, pady=5, padx=10)
            
            icon_label = ttk.Label(card, text=icon, font=('微软雅黑', 24))
            icon_label.pack(side=tk.LEFT, padx=15)
            
            info_label = ttk.Label(card, text=text, font=('微软雅黑', 10))
            info_label.pack(side=tk.TOP, anchor=tk.W)
            
            value_label = ttk.Label(card, text="--", font=('微软雅黑', 20, 'bold'))
            value_label.pack(side=tk.TOP, anchor=tk.W)
            
            self.stats_labels[key] = value_label
        
        # 最近记录列表
        recent_frame = ttk.LabelFrame(tab, text="近期服药记录", padding="10")
        recent_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        columns = ('日期', '药物', '状态', '时间')
        self.recent_tree = ttk.Treeview(recent_frame, columns=columns, show='headings', height=8)
        
        self.recent_tree.heading('日期', text='日期')
        self.recent_tree.heading('药物', text='药物名称')
        self.recent_tree.heading('状态', text='状态')
        self.recent_tree.heading('时间', text='服药时间')
        
        self.recent_tree.column('日期', width=100)
        self.recent_tree.column('药物', width=150)
        self.recent_tree.column('状态', width=80)
        self.recent_tree.column('时间', width=100)
        
        self.recent_tree.pack(fill=tk.BOTH, expand=True)
    
    def _create_about_tab(self):
        """创建关于页面"""
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="使用说明")
        
        # 说明内容
        info_text = """
╔══════════════════════════════════════════════════════════════╗
║                  智慧养老 - 用药提醒系统                        ║
║                  Smart Elderly Medication Reminder            ║
╠══════════════════════════════════════════════════════════════╣
║                                                                ║
║  【系统简介】                                                   ║
║  本系统专为老年人设计，用于管理日常用药信息和提醒服药。           ║
║  系统具有友好的图形界面，操作简单直观。                           ║
║                                                                ║
║  【主要功能】                                                   ║
║  1. 药物管理                                                    ║
║     - 添加、修改、删除药物信息                                   ║
║     - 设置服药时间和频率                                        ║
║     - 启用/禁用提醒功能                                         ║
║     - 支持药物搜索查询                                          ║
║                                                                ║
║  2. 用药提醒                                                    ║
║     - 定时弹出系统通知提醒服药                                   ║
║     - 自动记录待服药任务                                        ║
║                                                                ║
║  3. 用药记录                                                    ║
║     - 记录每次服药情况                                          ║
║     - 支持标记已服用/未服用                                     ║
║     - 查询历史记录                                              ║
║                                                                ║
║  4. 统计报表                                                    ║
║     - 统计服药依从率                                            ║
║     - 查看服药历史记录                                          ║
║                                                                ║
║  【使用指南】                                                   ║
║                                                                ║
║  添加药物：                                                     ║
║  1. 点击"药物管理"标签页                                        ║
║  2. 点击右侧"添加药物"按钮                                      ║
║  3. 填写药物信息并保存                                          ║
║                                                                ║
║  服药提醒：                                                     ║
║  - 系统会在设定时间自动弹出提醒                                  ║
║  - 点击"用药记录"可标记服药情况                                  ║
║                                                                ║
║  【注意事项】                                                   ║
║  - 请确保系统通知权限已开启                                      ║
║  - 建议保持程序在后台运行                                       ║
║  - 数据会自动保存到本地                                         ║
║                                                                ║
║  【快捷操作】                                                   ║
║  - 双击药物列表项可快速查看详情                                  ║
║  - 使用搜索框可快速查找药物                                      ║
║                                                                ║
╚══════════════════════════════════════════════════════════════╝
        """
        
        text_widget = tk.Text(tab, wrap=tk.WORD, font=('微软雅黑', 11))
        text_widget.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        text_widget.insert('1.0', info_text)
        text_widget.config(state='disabled')  # 只读模式
    
    # ==================== 事件处理方法 ====================
    
    def _refresh_medications(self):
        """刷新药物列表"""
        # 清空列表
        for item in self.med_tree.get_children():
            self.med_tree.delete(item)
        
        # 添加药物
        for med in self.med_manager.get_all_medications():
            times_str = ', '.join(med.times)
            status = "已启用" if med.is_active else "已禁用"
            
            self.med_tree.insert('', tk.END, values=(
                med.med_id,
                med.name,
                f"{med.dosage}{med.unit}",
                times_str,
                status
            ))
    
    def _refresh_records(self):
        """刷新用药记录"""
        for item in self.record_tree.get_children():
            self.record_tree.delete(item)
        
        records = self.record_manager.get_recent_records(30)
        # 按时间倒序
        records.sort(key=lambda x: x.scheduled_time, reverse=True)
        
        for record in records:
            self.record_tree.insert('', tk.END, values=(
                record.record_id[:15] + '...' if len(record.record_id) > 15 else record.record_id,
                record.med_name,
                record.scheduled_time,
                record.actual_time or '--',
                record.status,
                record.note or ''
            ))
    
    def _refresh_statistics(self):
        """刷新统计数据"""
        days = self.stats_days_var.get()
        stats = self.record_manager.get_statistics(days)
        
        # 更新统计卡片
        self.stats_labels['total'].config(text=str(stats['total']))
        self.stats_labels['taken'].config(text=str(stats['taken']))
        self.stats_labels['missed'].config(text=str(stats['missed']))
        self.stats_labels['pending'].config(text=str(stats['pending']))
        self.stats_labels['adherence_rate'].config(text=f"{stats['adherence_rate']:.1f}%")
        
        # 更新近期记录
        for item in self.recent_tree.get_children():
            self.recent_tree.delete(item)
        
        records = self.record_manager.get_recent_records(days)
        records.sort(key=lambda x: x.scheduled_time, reverse=True)
        
        for record in records[:20]:
            parts = record.scheduled_time.split()
            date = parts[0] if parts else ''
            time_part = parts[1] if len(parts) > 1 else ''
            
            self.recent_tree.insert('', tk.END, values=(
                date, record.med_name, record.status, time_part
            ))
    
    def _on_medication_selected(self, event):
        """药物列表选中事件"""
        selection = self.med_tree.selection()
        if not selection:
            return
        
        item = self.med_tree.item(selection[0])
        values = item['values']
        med_id = values[0]
        
        med = self.med_manager.get_medication(med_id)
        if med:
            self._show_medication_detail(med)
    
    def _show_medication_detail(self, med):
        """显示药物详情"""
        self.med_detail_text.config(state='normal')
        self.med_detail_text.delete('1.0', tk.END)
        
        detail = f"""【药物详情】

编号: {med.med_id}
名称: {med.name}
剂量: {med.dosage}{med.unit}
频率: {self._get_frequency_text(med.frequency)}
时间: {', '.join(med.times)}
状态: {'已启用' if med.is_active else '已禁用'}
备注: {med.note or '无'}
创建时间: {med.created_at}"""
        
        self.med_detail_text.insert('1.0', detail)
        self.med_detail_text.config(state='disabled')
    
    def _get_frequency_text(self, freq):
        """获取频率描述"""
        freq_map = {
            'daily': '每日',
            'weekly': '每周',
            'custom': '自定义'
        }
        return freq_map.get(freq, freq)
    
    def _on_add_medication(self):
        """添加药物"""
        dialog = MedicationDialog(self.root, "添加药物")
        if dialog.result:
            name, dosage, unit, freq, times, note = dialog.result
            try:
                self.med_manager.add_medication(name, dosage, unit, freq, times, note)
                self._refresh_medications()
                messagebox.showinfo("成功", f"药物 '{name}' 添加成功！")
            except Exception as e:
                messagebox.showerror("错误", f"添加失败: {e}")
    
    def _on_edit_medication(self):
        """编辑药物"""
        selection = self.med_tree.selection()
        if not selection:
            messagebox.showwarning("提示", "请先选择要修改的药物")
            return
        
        item = self.med_tree.item(selection[0])
        med_id = item['values'][0]
        med = self.med_manager.get_medication(med_id)
        
        if med:
            dialog = MedicationDialog(self.root, "修改药物", med)
            if dialog.result:
                name, dosage, unit, freq, times, note = dialog.result
                try:
                    self.med_manager.update_medication(
                        med_id, name=name, dosage=dosage, unit=unit,
                        frequency=freq, times=times, note=note
                    )
                    self._refresh_medications()
                    messagebox.showinfo("成功", "药物信息已更新！")
                except Exception as e:
                    messagebox.showerror("错误", f"更新失败: {e}")
    
    def _on_delete_medication(self):
        """删除药物"""
        selection = self.med_tree.selection()
        if not selection:
            messagebox.showwarning("提示", "请先选择要删除的药物")
            return
        
        item = self.med_tree.item(selection[0])
        med_id = item['values'][0]
        med_name = item['values'][1]
        
        if messagebox.askyesno("确认", f"确定要删除药物 '{med_name}' 吗？"):
            try:
                self.med_manager.delete_medication(med_id)
                self._refresh_medications()
                self.med_detail_text.config(state='normal')
                self.med_detail_text.delete('1.0', tk.END)
                self.med_detail_text.config(state='disabled')
                messagebox.showinfo("成功", "药物已删除")
            except Exception as e:
                messagebox.showerror("错误", f"删除失败: {e}")
    
    def _on_toggle_reminder(self):
        """切换提醒状态"""
        selection = self.med_tree.selection()
        if not selection:
            messagebox.showwarning("提示", "请先选择药物")
            return
        
        item = self.med_tree.item(selection[0])
        med_id = item['values'][0]
        med = self.med_manager.get_medication(med_id)
        
        if med:
            new_status = not med.is_active
            self.med_manager.update_medication(med_id, is_active=new_status)
            self._refresh_medications()
            status = "启用" if new_status else "禁用"
            messagebox.showinfo("成功", f"提醒已{status}")
    
    def _on_search_medication(self):
        """搜索药物"""
        keyword = self.search_var.get().strip()
        if not keyword:
            self._show_all_medications()
            return
        
        # 清空列表
        for item in self.med_tree.get_children():
            self.med_tree.delete(item)
        
        results = self.med_manager.search_medications(keyword)
        for med in results:
            times_str = ', '.join(med.times)
            status = "已启用" if med.is_active else "已禁用"
            
            self.med_tree.insert('', tk.END, values=(
                med.med_id, med.name, f"{med.dosage}{med.unit}",
                times_str, status
            ))
    
    def _show_all_medications(self):
        """显示所有药物"""
        self.search_var.set('')
        self._refresh_medications()
    
    def _on_record_selected(self, event):
        """记录选中事件"""
        pass  # 可根据需要添加
    
    def _query_records_by_date(self, date_str=None):
        """按日期查询记录"""
        if date_str is None:
            date_str = self.record_date_var.get().strip()
        
        if not date_str:
            date_str = datetime.now().strftime("%Y-%m-%d")
        
        # 清空列表
        for item in self.record_tree.get_children():
            self.record_tree.delete(item)
        
        records = self.record_manager.get_records_by_date(date_str)
        for record in records:
            self.record_tree.insert('', tk.END, values=(
                record.record_id[:15] + '...' if len(record.record_id) > 15 else record.record_id,
                record.med_name,
                record.scheduled_time,
                record.actual_time or '--',
                record.status,
                record.note or ''
            ))
    
    def _mark_taken(self):
        """标记已服用"""
        selection = self.record_tree.selection()
        if not selection:
            messagebox.showwarning("提示", "请先选择要标记的记录")
            return
        
        item = self.record_tree.item(selection[0])
        record_id = item['values'][0]
        
        # 获取完整ID
        records = self.record_manager.get_recent_records(30)
        full_record = None
        for r in records:
            if r.record_id.startswith(record_id.rstrip('...')):
                full_record = r
                break
        
        if full_record:
            note = simpledialog.askstring("备注", "请输入备注（可选）:")
            full_record.mark_taken(note or "")
            self.record_manager._save_data()
            self._refresh_records()
            self._refresh_statistics()
            messagebox.showinfo("成功", "已标记为已服用")
    
    def _mark_missed(self):
        """标记未服用"""
        selection = self.record_tree.selection()
        if not selection:
            messagebox.showwarning("提示", "请先选择要标记的记录")
            return
        
        item = self.record_tree.item(selection[0])
        record_id = item['values'][0]
        
        # 获取完整ID
        records = self.record_manager.get_recent_records(30)
        full_record = None
        for r in records:
            if r.record_id.startswith(record_id.rstrip('...')):
                full_record = r
                break
        
        if full_record:
            note = simpledialog.askstring("备注", "请输入备注（可选）:")
            full_record.mark_missed(note or "")
            self.record_manager._save_data()
            self._refresh_records()
            self._refresh_statistics()
            messagebox.showinfo("成功", "已标记为未服用")
    
    def _start_auto_refresh(self):
        """启动自动刷新"""
        def auto_refresh():
            self._refresh_records()
            self.root.after(60000, auto_refresh)  # 每分钟刷新
        
        self.root.after(60000, auto_refresh)
    
    def run(self):
        """运行应用程序"""
        self.root.mainloop()
    
    def on_closing(self):
        """关闭应用程序"""
        if messagebox.askokcancel("退出", "确定要退出程序吗？"):
            self.reminder_manager.stop()
            self.root.destroy()


class MedicationDialog(tk.Toplevel):
    """
    药物信息对话框
    用于添加和编辑药物信息
    """
    
    def __init__(self, parent, title, medication=None):
        """
        初始化对话框
        
        Args:
            parent: 父窗口
            title: 对话框标题
            medication: 要编辑的药物对象，None表示添加新药物
        """
        super().__init__(parent)
        self.title(title)
        self.geometry("450x500")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        
        self.result = None
        self.medication = medication
        
        self._create_widgets()
        
        if medication:
            self._load_medication_data()
        
        # 居中显示
        self.update_idletasks()
        x = (self.winfo_screenwidth() - self.winfo_width()) // 2
        y = (self.winfo_screenheight() - self.winfo_height()) // 2
        self.geometry(f"+{x}+{y}")
        
        self.wait_window()
    
    def _create_widgets(self):
        """创建对话框组件"""
        main_frame = ttk.Frame(self, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 药物名称
        ttk.Label(main_frame, text="药物名称*:").grid(row=0, column=0, sticky=tk.W, pady=8)
        self.name_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.name_var, width=25).grid(row=0, column=1, sticky=tk.EW, pady=8)
        
        # 剂量
        ttk.Label(main_frame, text="剂量*:").grid(row=1, column=0, sticky=tk.W, pady=8)
        dose_frame = ttk.Frame(main_frame)
        dose_frame.grid(row=1, column=1, sticky=tk.EW, pady=8)
        
        self.dosage_var = tk.StringVar()
        ttk.Entry(dose_frame, textvariable=self.dosage_var, width=15).pack(side=tk.LEFT)
        
        self.unit_var = tk.StringVar(value="片")
        unit_combo = ttk.Combobox(dose_frame, textvariable=self.unit_var, 
                                  values=['片', '粒', 'ml', 'mg', '袋', '支'],
                                  width=8, state='readonly')
        unit_combo.pack(side=tk.LEFT, padx=(5, 0))
        
        # 频率
        ttk.Label(main_frame, text="服药频率*:").grid(row=2, column=0, sticky=tk.W, pady=8)
        self.freq_var = tk.StringVar(value="daily")
        freq_frame = ttk.Frame(main_frame)
        freq_frame.grid(row=2, column=1, sticky=tk.W, pady=8)
        
        ttk.Radiobutton(freq_frame, text="每日", variable=self.freq_var,
                       value="daily").pack(side=tk.LEFT)
        ttk.Radiobutton(freq_frame, text="每周", variable=self.freq_var,
                       value="weekly").pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(freq_frame, text="自定义", variable=self.freq_var,
                       value="custom").pack(side=tk.LEFT)
        
        # 服药时间
        ttk.Label(main_frame, text="服药时间*:").grid(row=3, column=0, sticky=tk.NW, pady=8)
        self.times_frame = ttk.Frame(main_frame)
        self.times_frame.grid(row=3, column=1, sticky=tk.EW, pady=8)
        
        self.time_vars = []
        self._add_time_field()
        
        ttk.Button(main_frame, text="+ 添加时间", command=self._add_time_field).grid(
            row=4, column=1, sticky=tk.W, pady=5)
        
        # 备注
        ttk.Label(main_frame, text="备注:").grid(row=5, column=0, sticky=tk.NW, pady=8)
        self.note_text = tk.Text(main_frame, width=25, height=4, wrap=tk.WORD)
        self.note_text.grid(row=5, column=1, sticky=tk.EW, pady=8)
        
        # 按钮
        btn_frame = ttk.Frame(main_frame)
        btn_frame.grid(row=6, column=0, columnspan=2, pady=20)
        
        ttk.Button(btn_frame, text="保存", command=self._on_save,
                  style='Primary.TButton').pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text="取消", command=self.destroy).pack(side=tk.LEFT)
        
        main_frame.columnconfigure(1, weight=1)
    
    def _add_time_field(self):
        """添加时间输入框"""
        frame = ttk.Frame(self.times_frame)
        frame.pack(fill=tk.X, pady=2)
        
        var = tk.StringVar(value="08:00")
        ttk.Entry(frame, textvariable=var, width=10).pack(side=tk.LEFT)
        ttk.Label(frame, text="时:分").pack(side=tk.LEFT, padx=5)
        
        # 删除按钮（如果不是第一个）
        if len(self.time_vars) > 0:
            ttk.Button(frame, text="×", width=3, 
                      command=lambda f=frame: self._remove_time_field(f)).pack(side=tk.LEFT)
        
        self.time_vars.append((var, frame))
    
    def _remove_time_field(self, frame):
        """移除时间输入框"""
        for i, (var, f) in enumerate(self.time_vars):
            if f == frame:
                self.time_vars.pop(i)
                frame.destroy()
                break
    
    def _load_medication_data(self):
        """加载药物数据到表单"""
        med = self.medication
        self.name_var.set(med.name)
        self.dosage_var.set(med.dosage)
        self.unit_var.set(med.unit)
        self.freq_var.set(med.frequency)
        self.note_text.insert('1.0', med.note)
        
        # 加载时间
        for i, time_str in enumerate(med.times):
            if i == 0:
                self.time_vars[0][0].set(time_str)
            else:
                self._add_time_field()
                self.time_vars[-1][0].set(time_str)
    
    def _on_save(self):
        """保存药物信息"""
        # 验证
        name = self.name_var.get().strip()
        dosage = self.dosage_var.get().strip()
        unit = self.unit_var.get()
        freq = self.freq_var.get()
        note = self.note_text.get('1.0', tk.END).strip()
        
        if not name:
            messagebox.showwarning("提示", "请输入药物名称")
            return
        
        if not dosage:
            messagebox.showwarning("提示", "请输入剂量")
            return
        
        # 验证剂量为数字
        try:
            float(dosage)
        except ValueError:
            messagebox.showwarning("提示", "剂量必须是数字")
            return
        
        # 获取时间
        times = []
        for var, frame in self.time_vars:
            time_str = var.get().strip()
            if time_str:
                # 验证时间格式
                try:
                    datetime.strptime(time_str, "%H:%M")
                    times.append(time_str)
                except ValueError:
                    messagebox.showwarning("提示", f"时间 '{time_str}' 格式不正确，请使用 HH:MM 格式")
                    return
        
        if not times:
            messagebox.showwarning("提示", "请至少添加一个服药时间")
            return
        
        self.result = (name, dosage, unit, freq, times, note)
        self.destroy()


# ==================== 主程序入口 ====================

def main():
    """主函数 - 程序入口"""
    print("=" * 50)
    print("智慧养老 - 用药提醒系统")
    print("Smart Elderly Medication Reminder System")
    print("=" * 50)
    print("\n正在启动系统...")
    
    try:
        app = MedicationReminderApp()
        print("系统启动成功！")
        print("提示：保持程序在后台运行以接收用药提醒")
        print("-" * 50)
        app.run()
    except Exception as e:
        print(f"\n系统启动失败: {e}")
        import traceback
        traceback.print_exc()
        input("\n按 Enter 键退出...")


if __name__ == "__main__":
    main()
