from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QListWidget, QListWidgetItem, QFormLayout, QLineEdit,
    QSpinBox, QComboBox, QTextEdit, QPushButton, QLabel,
    QMessageBox, QFileDialog, QGroupBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

from storage import Storage, Record, Track


class TrackTableWidget(QTableWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setColumnCount(3)
        self.setHorizontalHeaderLabels(["曲目名称", "BPM", "时长"])
        self.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed)

    def load_tracks(self, tracks):
        self.setRowCount(0)
        if tracks:
            for track in tracks:
                if track:
                    self.add_track(track)

    def add_track(self, track=None):
        row = self.rowCount()
        self.insertRow(row)
        if track:
            self.setItem(row, 0, QTableWidgetItem(track.name))
            self.setItem(row, 1, QTableWidgetItem(str(track.bpm)))
            self.setItem(row, 2, QTableWidgetItem(track.duration))
        else:
            self.setItem(row, 0, QTableWidgetItem(""))
            self.setItem(row, 1, QTableWidgetItem("0"))
            self.setItem(row, 2, QTableWidgetItem(""))

    def remove_selected(self):
        rows = sorted(set(index.row() for index in self.selectedIndexes()), reverse=True)
        for row in rows:
            self.removeRow(row)

    def get_tracks(self):
        tracks = []
        for row in range(self.rowCount()):
            name_item = self.item(row, 0)
            bpm_item = self.item(row, 1)
            duration_item = self.item(row, 2)
            name = str(name_item.text()).strip() if name_item else ""
            try:
                bpm_text = str(bpm_item.text()).strip() if bpm_item else ""
                bpm = int(bpm_text) if bpm_text else 0
            except (ValueError, TypeError):
                bpm = 0
            duration = str(duration_item.text()).strip() if duration_item else ""
            if name:
                tracks.append(Track(name=str(name), bpm=int(bpm), duration=str(duration)))
        return tracks

    def add_track(self, track=None):
        row = self.rowCount()
        self.insertRow(row)
        if track:
            name = str(track.name) if track.name else ""
            bpm = str(int(track.bpm)) if track.bpm else "0"
            duration = str(track.duration) if track.duration else ""
            self.setItem(row, 0, QTableWidgetItem(name))
            self.setItem(row, 1, QTableWidgetItem(bpm))
            self.setItem(row, 2, QTableWidgetItem(duration))
        else:
            self.setItem(row, 0, QTableWidgetItem(""))
            self.setItem(row, 1, QTableWidgetItem("0"))
            self.setItem(row, 2, QTableWidgetItem(""))


class RecordFormWidget(QWidget):
    def __init__(self, storage, parent=None):
        super().__init__(parent)
        self.storage = storage
        self.current_record_id = None
        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)

        title_label = QLabel("唱片详情")
        title_label.setFont(title_font)
        main_layout.addWidget(title_label)

        form_group = QGroupBox("基本信息")
        form_layout = QFormLayout(form_group)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("输入唱片名称")
        form_layout.addRow("唱片名称:", self.name_edit)

        self.artist_edit = QLineEdit()
        self.artist_edit.setPlaceholderText("输入艺术家/乐队名称")
        form_layout.addRow("艺术家:", self.artist_edit)

        self.year_spin = QSpinBox()
        self.year_spin.setRange(1900, 2100)
        self.year_spin.setValue(0)
        self.year_spin.setSpecialValueText("未指定")
        form_layout.addRow("发行年份:", self.year_spin)

        self.genre_combo = QComboBox()
        self.genre_combo.setEditable(True)
        self.genre_combo.setPlaceholderText("选择或输入音乐流派")
        form_layout.addRow("音乐流派:", self.genre_combo)

        self.style_tags_edit = QLineEdit()
        self.style_tags_edit.setPlaceholderText("输入风格标签，用逗号分隔 (如: Jazz, Fusion)")
        form_layout.addRow("风格标签:", self.style_tags_edit)

        main_layout.addWidget(form_group)

        tracks_group = QGroupBox("曲目列表")
        tracks_layout = QVBoxLayout(tracks_group)

        self.track_table = TrackTableWidget()
        tracks_layout.addWidget(self.track_table)

        tracks_btn_layout = QHBoxLayout()
        self.add_track_btn = QPushButton("添加曲目")
        self.remove_track_btn = QPushButton("删除选中曲目")
        tracks_btn_layout.addWidget(self.add_track_btn)
        tracks_btn_layout.addWidget(self.remove_track_btn)
        tracks_btn_layout.addStretch()
        tracks_layout.addLayout(tracks_btn_layout)

        main_layout.addWidget(tracks_group)

        notes_group = QGroupBox("备注")
        notes_layout = QVBoxLayout(notes_group)
        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText("输入唱片相关备注信息...")
        notes_layout.addWidget(self.notes_edit)
        main_layout.addWidget(notes_group)

        btn_layout = QHBoxLayout()
        self.save_btn = QPushButton("保存")
        self.save_btn.setStyleSheet("background-color: #4CAF50; color: white; padding: 8px 16px;")
        self.new_btn = QPushButton("新建")
        self.delete_btn = QPushButton("删除")
        self.delete_btn.setStyleSheet("background-color: #f44336; color: white; padding: 8px 16px;")
        btn_layout.addWidget(self.new_btn)
        btn_layout.addWidget(self.save_btn)
        btn_layout.addWidget(self.delete_btn)
        btn_layout.addStretch()
        main_layout.addLayout(btn_layout)

        self._connect_signals()
        self.update_genre_combo()
        self.clear_form()

    def _connect_signals(self):
        self.add_track_btn.clicked.connect(lambda: self.track_table.add_track())
        self.remove_track_btn.clicked.connect(self.track_table.remove_selected)
        self.save_btn.clicked.connect(self.save_record)
        self.new_btn.clicked.connect(self.clear_form)
        self.delete_btn.clicked.connect(self.delete_current_record)

    def update_genre_combo(self):
        current = self.genre_combo.currentText()
        self.genre_combo.clear()
        self.genre_combo.addItem("")
        for genre in self.storage.get_all_genres():
            self.genre_combo.addItem(genre)
        self.genre_combo.setCurrentText(current)

    def load_record(self, record_id):
        record = self.storage.get_record(record_id)
        if record:
            self.current_record_id = str(record_id)
            self.name_edit.setText(str(record.name))
            self.artist_edit.setText(str(record.artist))
            try:
                year_val = int(record.release_year)
                self.year_spin.setValue(year_val if year_val > 0 else 0)
            except (ValueError, TypeError):
                self.year_spin.setValue(0)
            self.genre_combo.setCurrentText(str(record.genre))
            tags_text = ", ".join([str(t) for t in record.style_tags])
            self.style_tags_edit.setText(tags_text)
            self.track_table.load_tracks(record.tracks)
            self.notes_edit.setPlainText(str(record.notes))
            self.delete_btn.setEnabled(True)
        else:
            self.clear_form()

    def clear_form(self):
        self.current_record_id = None
        self.name_edit.clear()
        self.artist_edit.clear()
        self.year_spin.setValue(0)
        self.genre_combo.setCurrentText("")
        self.style_tags_edit.clear()
        self.track_table.setRowCount(0)
        self.notes_edit.clear()
        self.delete_btn.setEnabled(False)

    def _get_record_from_form(self):
        name = str(self.name_edit.text()).strip()
        if not name:
            QMessageBox.warning(self, "提示", "请输入唱片名称")
            return None

        artist = str(self.artist_edit.text()).strip()
        try:
            release_year = int(self.year_spin.value())
        except (ValueError, TypeError):
            release_year = 0
        genre = str(self.genre_combo.currentText()).strip()
        style_tags_text = str(self.style_tags_edit.text()).strip()
        style_tags = [str(tag).strip() for tag in style_tags_text.split(",") if str(tag).strip()]
        tracks = self.track_table.get_tracks()
        notes = str(self.notes_edit.toPlainText()).strip()

        return Record(
            name=str(name),
            artist=str(artist),
            release_year=int(release_year),
            genre=str(genre),
            style_tags=style_tags,
            tracks=tracks,
            notes=str(notes)
        )

    def save_record(self):
        record = self._get_record_from_form()
        if not record:
            return

        try:
            if self.current_record_id:
                success = self.storage.update_record(self.current_record_id, record)
                if success:
                    QMessageBox.information(self, "成功", "唱片信息已更新")
                    self.parent().parent().refresh_record_list()
                else:
                    QMessageBox.warning(self, "失败", "更新失败，未找到该唱片")
            else:
                record_id = self.storage.add_record(record)
                self.current_record_id = record_id
                QMessageBox.information(self, "成功", "唱片已添加")
                self.parent().parent().refresh_record_list()
                self.parent().parent().select_record(record_id)

            self.update_genre_combo()
        except (IOError, OSError, TypeError, ValueError) as e:
            QMessageBox.critical(self, "保存失败", f"保存数据时发生错误:\n{str(e)}\n\n请检查磁盘空间或文件权限。")

    def delete_current_record(self):
        if not self.current_record_id:
            return

        reply = QMessageBox.question(
            self, "确认删除",
            "确定要删除这张唱片吗？此操作不可撤销。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            success = self.storage.delete_record(self.current_record_id)
            if success:
                QMessageBox.information(self, "成功", "唱片已删除")
                self.clear_form()
                self.parent().parent().refresh_record_list()


class RecordListWidget(QWidget):
    def __init__(self, storage, parent=None):
        super().__init__(parent)
        self.storage = storage
        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)

        title_label = QLabel("唱片收藏")
        title_label.setFont(title_font)
        main_layout.addWidget(title_label)

        search_layout = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("搜索唱片、艺术家、曲目...")
        self.search_btn = QPushButton("搜索")
        self.clear_btn = QPushButton("清除")
        search_layout.addWidget(self.search_edit)
        search_layout.addWidget(self.search_btn)
        search_layout.addWidget(self.clear_btn)
        main_layout.addLayout(search_layout)

        filter_group = QGroupBox("筛选")
        filter_layout = QFormLayout(filter_group)

        self.filter_genre_combo = QComboBox()
        filter_layout.addRow("流派:", self.filter_genre_combo)

        self.filter_year_combo = QComboBox()
        filter_layout.addRow("年份:", self.filter_year_combo)

        bpm_layout = QHBoxLayout()
        self.bpm_min_spin = QSpinBox()
        self.bpm_min_spin.setRange(0, 300)
        self.bpm_min_spin.setPrefix("最小 BPM: ")
        self.bpm_max_spin = QSpinBox()
        self.bpm_max_spin.setRange(0, 300)
        self.bpm_max_spin.setPrefix("最大 BPM: ")
        self.bpm_max_spin.setValue(300)
        bpm_layout.addWidget(self.bpm_min_spin)
        bpm_layout.addWidget(self.bpm_max_spin)
        self.apply_bpm_btn = QPushButton("应用BPM筛选")
        bpm_layout.addWidget(self.apply_bpm_btn)
        filter_layout.addRow("BPM范围:", bpm_layout)

        self.reset_filter_btn = QPushButton("重置筛选")
        filter_layout.addRow("", self.reset_filter_btn)

        main_layout.addWidget(filter_group)

        self.record_list = QListWidget()
        self.record_list.setAlternatingRowColors(True)
        main_layout.addWidget(self.record_list, stretch=1)

        stats_label = QLabel("唱片总数: 0")
        self.stats_label = stats_label
        main_layout.addWidget(stats_label)

        self._connect_signals()
        self.refresh_filters()
        self.load_records()

    def _connect_signals(self):
        self.search_btn.clicked.connect(self.load_records)
        self.search_edit.returnPressed.connect(self.load_records)
        self.clear_btn.clicked.connect(self.clear_search)
        self.filter_genre_combo.currentTextChanged.connect(self.load_records)
        self.filter_year_combo.currentTextChanged.connect(self.load_records)
        self.apply_bpm_btn.clicked.connect(self.load_records)
        self.reset_filter_btn.clicked.connect(self.reset_filters)
        self.record_list.currentItemChanged.connect(self._on_record_selected)

    def _on_record_selected(self, current, previous):
        if current:
            record_id = current.data(Qt.UserRole)
            if hasattr(self.parent(), 'parent'):
                main_window = self.parent().parent()
                if hasattr(main_window, 'load_record'):
                    main_window.load_record(record_id)

    def refresh_filters(self):
        current_genre = str(self.filter_genre_combo.currentText())
        current_year = str(self.filter_year_combo.currentText())

        self.filter_genre_combo.blockSignals(True)
        self.filter_genre_combo.clear()
        self.filter_genre_combo.addItem("全部流派", "")
        for genre in self.storage.get_all_genres():
            self.filter_genre_combo.addItem(str(genre), str(genre))
        self.filter_genre_combo.setCurrentText(current_genre)
        self.filter_genre_combo.blockSignals(False)

        self.filter_year_combo.blockSignals(True)
        self.filter_year_combo.clear()
        self.filter_year_combo.addItem("全部年份", "")
        for year in self.storage.get_all_years():
            try:
                year_val = int(year)
                self.filter_year_combo.addItem(str(year_val), year_val)
            except (ValueError, TypeError):
                continue
        self.filter_year_combo.setCurrentText(current_year)
        self.filter_year_combo.blockSignals(False)

    def load_records(self):
        keyword = str(self.search_edit.text()).strip()
        genre = self.filter_genre_combo.currentData()
        year_data = self.filter_year_combo.currentData()

        try:
            min_bpm = int(self.bpm_min_spin.value())
        except (ValueError, TypeError):
            min_bpm = 0
        try:
            max_bpm = int(self.bpm_max_spin.value())
        except (ValueError, TypeError):
            max_bpm = 300

        if keyword:
            records = self.storage.search_records(keyword)
        else:
            records = self.storage.get_all_records()

        if genre:
            genre_str = str(genre).lower()
            records = [r for r in records if str(r.genre).lower() == genre_str]
        if year_data:
            try:
                year_val = int(year_data)
                records = [r for r in records if int(r.release_year) == year_val]
            except (ValueError, TypeError):
                pass
        if min_bpm > 0 or max_bpm < 300:
            filtered = []
            for r in records:
                for t in r.tracks:
                    try:
                        if min_bpm <= int(t.bpm) <= max_bpm:
                            filtered.append(r)
                            break
                    except (ValueError, TypeError):
                        continue
            records = filtered

        self.record_list.clear()
        for record in records:
            try:
                display_text = f"{str(record.name)} - {str(record.artist)}"
                if int(record.release_year) > 0:
                    display_text += f" ({int(record.release_year)})"
                if str(record.genre):
                    display_text += f" [{str(record.genre)}]"
                item = QListWidgetItem(display_text)
                item.setData(Qt.UserRole, str(record.id))
                if record.style_tags:
                    item.setToolTip("风格标签: " + ", ".join([str(t) for t in record.style_tags]))
                self.record_list.addItem(item)
            except Exception:
                continue

        self.stats_label.setText(f"唱片总数: {len(records)}")

    def clear_search(self):
        self.search_edit.clear()
        self.load_records()

    def reset_filters(self):
        self.search_edit.clear()
        self.filter_genre_combo.setCurrentIndex(0)
        self.filter_year_combo.setCurrentIndex(0)
        self.bpm_min_spin.setValue(0)
        self.bpm_max_spin.setValue(300)
        self.load_records()

    def select_record(self, record_id):
        for i in range(self.record_list.count()):
            item = self.record_list.item(i)
            if item.data(Qt.UserRole) == record_id:
                self.record_list.setCurrentItem(item)
                break


class MainWindow(QMainWindow):
    def __init__(self, storage):
        super().__init__()
        self.storage = storage
        self._init_ui()
        self._init_menu()

    def _init_ui(self):
        self.setWindowTitle("黑胶唱片管理系统")
        self.setGeometry(100, 100, 1200, 800)
        self.setMinimumSize(900, 600)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        splitter = QSplitter(Qt.Horizontal)

        self.record_list_widget = RecordListWidget(self.storage)
        self.record_form_widget = RecordFormWidget(self.storage)

        splitter.addWidget(self.record_list_widget)
        splitter.addWidget(self.record_form_widget)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 5)
        splitter.setSizes([400, 800])

        main_layout.addWidget(splitter, stretch=1)

        self.statusBar().showMessage(f"数据文件: {self.storage.data_file}")

    def _init_menu(self):
        menubar = self.menuBar()

        file_menu = menubar.addMenu("文件")

        import_action = file_menu.addAction("导入唱片库")
        import_action.triggered.connect(self.import_records)

        export_action = file_menu.addAction("导出唱片库")
        export_action.triggered.connect(self.export_records)

        file_menu.addSeparator()

        exit_action = file_menu.addAction("退出")
        exit_action.triggered.connect(self.close)

        help_menu = menubar.addMenu("帮助")
        about_action = help_menu.addAction("关于")
        about_action.triggered.connect(self.show_about)

    def refresh_record_list(self):
        self.record_list_widget.refresh_filters()
        self.record_list_widget.load_records()
        self.record_form_widget.update_genre_combo()

    def load_record(self, record_id):
        self.record_form_widget.load_record(record_id)

    def select_record(self, record_id):
        self.record_list_widget.select_record(record_id)

    def import_records(self):
        filepath, _ = QFileDialog.getOpenFileName(
            self, "导入唱片库", "", "JSON 文件 (*.json)"
        )
        if filepath:
            try:
                count = self.storage.import_records(filepath, merge=True)
                QMessageBox.information(self, "成功", f"成功导入 {count} 条唱片记录")
                self.refresh_record_list()
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导入失败: {str(e)}")

    def export_records(self):
        filepath, _ = QFileDialog.getSaveFileName(
            self, "导出唱片库", "records_backup.json", "JSON 文件 (*.json)"
        )
        if filepath:
            try:
                self.storage.export_records(filepath)
                QMessageBox.information(self, "成功", "唱片库已成功导出")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导出失败: {str(e)}")

    def show_about(self):
        QMessageBox.about(
            self, "关于",
            "黑胶唱片管理系统\n\n"
            "版本 1.1\n"
            "为黑胶唱片收藏家设计的本地桌面管理工具\n\n"
            f"数据文件位置:\n{self.storage.data_file}\n\n"
            "功能特性:\n"
            "• 唱片信息管理（名称、艺术家、年份、流派）\n"
            "• 曲目列表管理（名称、BPM、时长）\n"
            "• 多维度搜索与筛选\n"
            "• 风格标签分类\n"
            "• 数据导入导出"
        )
