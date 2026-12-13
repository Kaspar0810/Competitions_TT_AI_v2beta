
import os
import json
import pymysql

CONFIG_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "db_config.json"
)

DEFAULT_CONFIG = {
    "user": "root",
    "password": "db_pass",
    "host": "localhost",
    "port": 3306,
    "database": "mysql_db",
}


def load_db_config():
    """Читает конфиг БД из файла. При отсутствии — дефолт."""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                cfg = json.load(f)
            # дополнить дефолтами недостающие поля
            for k, v in DEFAULT_CONFIG.items():
                cfg.setdefault(k, v)
            return cfg
        except Exception:
            pass
    return dict(DEFAULT_CONFIG)


def save_db_config(cfg):
    """Сохраняет конфиг БД в файл."""
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def check_mysql_connection(cfg=None):
    """Проверяет подключение к серверу MySQL (без базы)."""
    if cfg is None:
        cfg = load_db_config()
    try:
        conn = pymysql.connect(
            user=cfg["user"], password=cfg["password"],
            host=cfg["host"], port=cfg["port"],
            connect_timeout=5,
        )
        conn.close()
        return True, ""
    except pymysql.err.OperationalError as e:
        code = e.args[0] if e.args else 0
        if code == 1045:
            return False, "Неверный логин или пароль MySQL."
        if code == 2003:
            return False, "MySQL-сервер не запущен или недоступен."
        return False, f"Ошибка MySQL: {e}"
    except Exception as e:
        return False, f"Ошибка подключения: {e}"


def ensure_database(cfg=None):
    """Создаёт базу данных, если её нет."""
    if cfg is None:
        cfg = load_db_config()
    try:
        conn = pymysql.connect(
            user=cfg["user"], password=cfg["password"],
            host=cfg["host"], port=cfg["port"], charset="utf8mb4",
        )
        cur = conn.cursor()
        cur.execute(
            f"CREATE DATABASE IF NOT EXISTS `{cfg['database']}` "
            f"CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
        conn.commit()
        cur.close()
        conn.close()
        return True, ""
    except Exception as e:
        return False, f"Не удалось создать базу: {e}"


def ensure_tables():
    """Создаёт все таблицы через peewee.create_tables (safe=True)."""
    try:
        from models import (
            db, init_from_config,
            Title, Coach, Region, City, Patronymic, Player, Players_full,
            Players_double, System, Choice, Delete_player, Result,
            Referee, Team, Choice_Team, Game_list, R1_list_m, R1_list_d,
            R_list_d, R_list_m, Choice_double_player, GskMember, Plan
        )
        init_from_config()  # гарантируем актуальные параметры db
        if not db.is_closed():
            db.close()
        db.connect()

        db.create_tables([
            Title, Coach, Region, City, Patronymic, Player, Players_full,
            Players_double, System, Choice, Delete_player, Result,
            Referee, Team, Choice_Team, Game_list, R1_list_m, R1_list_d,
            R_list_d, R_list_m, Choice_double_player, GskMember, Plan
        ], safe=True)
        return True, ""
    except Exception as e:
        import traceback
        traceback.print_exc()
        return False, f"Не удалось создать таблицы: {e}"


# ==================== ДИАЛОГ ПОДКЛЮЧЕНИЯ ====================

def _make_mysql_dialog(cfg, error_msg, parent):
    from PyQt5.QtWidgets import (
        QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
        QLineEdit, QSpinBox, QFormLayout, QMessageBox
    )

    class MySQLConnectionDialog(QDialog):
        def __init__(self):
            super().__init__(parent)
            self.setWindowTitle("Подключение к MySQL")
            self.setModal(True)
            self.setMinimumWidth(480)

            layout = QVBoxLayout(self)

            if error_msg:
                err = QLabel(f"⚠ {error_msg}")
                err.setStyleSheet(
                    "color:#b00; background:#fff3e0; padding:8px; "
                    "border-radius:4px; font-weight:bold;"
                )
                err.setWordWrap(True)
                layout.addWidget(err)

            hint = QLabel(
                "Убедитесь, что MySQL установлен и служба запущена.\n"
                "Стандартные параметры: localhost, порт 3306."
            )
            hint.setStyleSheet("color:#333; background:#f5f5f5; padding:8px; "
                               "border-radius:4px;")
            hint.setWordWrap(True)
            layout.addWidget(hint)

            form = QFormLayout()
            self.user_edit = QLineEdit(cfg.get("user", "root"))
            self.pass_edit = QLineEdit(cfg.get("password", ""))
            self.pass_edit.setEchoMode(QLineEdit.Password)
            self.host_edit = QLineEdit(cfg.get("host", "localhost"))
            self.port_spin = QSpinBox()
            self.port_spin.setRange(1, 65535)
            self.port_spin.setValue(int(cfg.get("port", 3306)))
            self.db_edit = QLineEdit(cfg.get("database", "mysql_db"))

            form.addRow("Пользователь:", self.user_edit)
            form.addRow("Пароль:", self.pass_edit)
            form.addRow("Хост:", self.host_edit)
            form.addRow("Порт:", self.port_spin)
            form.addRow("Имя базы:", self.db_edit)
            layout.addLayout(form)

            btn = QHBoxLayout()
            help_btn = QPushButton("❓ Как установить MySQL")
            help_btn.clicked.connect(self._show_help)
            btn.addWidget(help_btn)
            btn.addStretch()

            test_btn = QPushButton("🔌 Проверить")
            test_btn.clicked.connect(self._test)
            btn.addWidget(test_btn)

            ok_btn = QPushButton("OK")
            ok_btn.setStyleSheet("background:#4CAF50; color:white; "
                                 "padding:6px 14px; font-weight:bold;")
            ok_btn.clicked.connect(self._ok)
            btn.addWidget(ok_btn)

            cancel_btn = QPushButton("Отмена")
            cancel_btn.clicked.connect(self.reject)
            btn.addWidget(cancel_btn)

            layout.addLayout(btn)

        def get_config(self):
            return {
                "user": self.user_edit.text().strip() or "root",
                "password": self.pass_edit.text(),
                "host": self.host_edit.text().strip() or "localhost",
                "port": self.port_spin.value(),
                "database": self.db_edit.text().strip() or "mysql_db",
            }

        def _test(self):
            ok, err = check_mysql_connection(self.get_config())
            if ok:
                QMessageBox.information(self, "Успех",
                                        "Подключение к MySQL работает.")
            else:
                QMessageBox.warning(self, "Ошибка", err)

        def _ok(self):
            ok, err = check_mysql_connection(self.get_config())
            if not ok:
                QMessageBox.warning(self, "Ошибка подключения", err)
                return
            self.accept()

        def _show_help(self):
            QMessageBox.information(self, "Как установить MySQL",
                "1. Скачайте MySQL Community Server:\n"
                "   https://dev.mysql.com/downloads/installer/\n\n"
                "2. Запустите установщик → «Developer Default».\n"
                "3. Придумайте и запомните пароль пользователя root.\n"
                "4. Убедитесь, что служба MySQL запущена\n"
                "   (Windows → «Службы» → MySQL80 → «Выполняется»).\n"
                "5. Введите логин (обычно «root») и ваш пароль в это окно.")

    return MySQLConnectionDialog()


def setup_database(parent=None):
    """
    Оркестратор первичной настройки БД.
    Возвращает True, если можно продолжать запуск.
    """
    from PyQt5.QtWidgets import QDialog, QMessageBox

    cfg = load_db_config()

    # ---------- 1. Проверка подключения ----------
    while True:
        ok, err = check_mysql_connection(cfg)
        if ok:
            break

        dlg = _make_mysql_dialog(cfg, err, parent)
        if dlg.exec_() != QDialog.Accepted:
            return False
        cfg = dlg.get_config()
        save_db_config(cfg)

        # Обновляем db внутри models
        try:
            from models import init_from_config
            init_from_config()
        except Exception as e:
            print(f"init_from_config: {e}")

    # ---------- 2. Создание базы ----------
    ok, err = ensure_database(cfg)
    if not ok:
        QMessageBox.critical(parent, "Ошибка БД",
                             f"Не удалось создать базу данных.\n\n{err}")
        return False

    # ---------- 3. Создание таблиц ----------
    ok, err = ensure_tables()
    if not ok:
        QMessageBox.critical(parent, "Ошибка таблиц",
                             f"Не удалось создать таблицы.\n\n{err}")
        return False

    return True