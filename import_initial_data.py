
import os
from datetime import datetime
import pandas as pd

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QCheckBox, QFileDialog, QMessageBox, QProgressBar,
    QFrame, QApplication,
)
from PyQt5.QtCore import Qt

from models import (
    db, Region, City, Coach, Patronymic, Players_full, Plan
)


class ReferenceDataImportDialog(QDialog):
    """
    Диалог импорта справочников: Регионы, Города, Тренеры,
    Отчества, Players_full.
    Используется при первичной настройке и через меню.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Импорт справочников")
        self.setModal(True)
        self.setMinimumWidth(760)

        self.selected_files = {
            "regions": None, "cities": None, "coaches": None,
            "patronymics": None, "players_full": None,
        }

        self._build_ui()
        self._refresh_counts()

    @staticmethod
    def _find_column(df, *keywords, exclude_keywords=(), exact=False):
        """Ищет колонку по ключевым словам (регистронезависимо).

        keywords        : подстроки для поиска (любое совпадение).
        exclude_keywords: подстроки для исключения.
        exact           : если True — имя колонки должно совпасть точно.
        """
        lower_excl = [e.lower() for e in exclude_keywords]
        for c in df.columns:
            cl = str(c).lower().strip().lstrip('\ufeff')
            if any(ex in cl for ex in lower_excl):
                continue
            for kw in keywords:
                kwl = kw.lower()
                if exact and cl == kwl:
                    return c
                if not exact and kwl in cl:
                    return c
        return None

    # --------------------------------------------------------------
    def _build_ui(self):
        layout = QVBoxLayout(self)

        info = QLabel(
            "Загрузите справочники (можно частично).\n"
            "Уже заполненные таблицы будут пропущены, если не указан файл."
        )
        info.setWordWrap(True)
        info.setStyleSheet("background:#f5f5f5; padding:8px; border-radius:4px;")
        layout.addWidget(info)

        layout.addWidget(self._make_row(
            "Регионы (Субъекты РФ)", "regions",
            "Excel: колонка «Субъект РФ» или «Регион»"))
        layout.addWidget(self._make_row(
            "Города", "cities",
            "Excel: колонки «Город», «Регион»"))
        layout.addWidget(self._make_row(
            "Тренеры", "coaches",
            "Excel: колонка «Тренер»"))
        layout.addWidget(self._make_row(
            "Отчества", "patronymics",
            "Excel: колонки «Отчество», «Пол» (м/ж)"))
        layout.addWidget(self._make_row(
            "Игроки (Players_full)", "players_full",
            "Excel: ФИО, дата рождения, город, регион, разряд, тренер, отчество, пол"))

        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color:#333; padding:6px;")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self.progress = QProgressBar()
        self.progress.setVisible(False)
        layout.addWidget(self.progress)

        btn_row = QHBoxLayout()
        import_btn = QPushButton("🚀 Импортировать выбранное")
        import_btn.setStyleSheet(
            "background:#4CAF50; color:white; padding:8px 16px; "
            "font-weight:bold;")
        import_btn.clicked.connect(self._do_import)
        skip_btn = QPushButton("Пропустить")
        skip_btn.clicked.connect(self.reject)
        btn_row.addWidget(import_btn)
        btn_row.addStretch()
        btn_row.addWidget(skip_btn)
        layout.addLayout(btn_row)

    def _make_row(self, title, key, hint):
        frame = QFrame()
        frame.setStyleSheet(
            "QFrame{background:#fafafa; border:1px solid #ddd; "
            "border-radius:4px; padding:4px;}")
        row = QHBoxLayout(frame)
        row.setContentsMargins(8, 4, 8, 4)

        cb = QCheckBox(title)
        cb.setMinimumWidth(180)
        cb.setChecked(True)
        setattr(self, f"cb_{key}", cb)
        row.addWidget(cb)

        lbl = QLabel("…")
        lbl.setStyleSheet("color:#666; font-size:11px;")
        setattr(self, f"lbl_{key}", lbl)
        row.addWidget(lbl, 1)

        btn = QPushButton("📂 Файл…")
        btn.setStyleSheet("padding:4px 10px;")
        setattr(self, f"btn_{key}", btn)

        def _pick(checked=False, k=key, t=title, l=lbl):
            path, _ = QFileDialog.getOpenFileName(
                self, f"Excel для «{t}»", "",
                "Excel (*.xlsx *.xls *.csv)")
            if not path:
                return
            self.selected_files[k] = path
            l.setText(os.path.basename(path))
            l.setStyleSheet("color:#2e7d32; font-weight:bold; font-size:11px;")

        btn.clicked.connect(_pick)
        row.addWidget(btn)

        return frame

    def _refresh_counts(self):
        try:
            db.connect(reuse_if_open=True)
            counts = {
                "regions": Region.select().count(),
                "cities": City.select().count(),
                "coaches": Coach.select().count(),
                "patronymics": Patronymic.select().count(),
                "players_full": Players_full.select().count(),
            }
            for key, cnt in counts.items():
                lbl = getattr(self, f"lbl_{key}", None)
                if lbl is None:
                    continue
                if cnt == 0:
                    lbl.setText("пусто — нужно загрузить")
                    lbl.setStyleSheet("color:#c62828; font-size:11px;")
                else:
                    lbl.setText(f"в базе: {cnt}")
                    lbl.setStyleSheet("color:#666; font-size:11px;")
        except Exception as e:
            self.status_label.setText(f"Ошибка проверки БД: {e}")

    # --------------------------------------------------------------
    def _do_import(self):
        tasks = []
        for key in ("regions", "cities", "coaches",
                    "patronymics", "players_full"):
            cb = getattr(self, f"cb_{key}")
            if not cb.isChecked():
                continue
            path = self.selected_files[key]
            if not path:
                # если таблица уже заполнена — пропустить молча
                try:
                    db.connect(reuse_if_open=True)
                    if self._count_for(key) > 0:
                        continue
                except Exception:
                    pass
                QMessageBox.warning(
                    self, "Нет файла",
                    f"«{cb.text()}» отмечено, но файл не выбран.")
                return
            tasks.append((key, path))

        if not tasks:
            QMessageBox.information(self, "Импорт", "Нечего импортировать.")
            return

        self.progress.setVisible(True)
        self.progress.setRange(0, len(tasks))
        self.progress.setValue(0)

        summary = []
        try:
            with db.atomic():
                for i, (key, path) in enumerate(tasks, 1):
                    self.status_label.setText(
                        f"Импорт: {key} ({i}/{len(tasks)})...")
                    QApplication.processEvents()

                    for i, (key, path) in enumerate(tasks, 1):
                        self.status_label.setText(f"Импорт: {key} ({i}/{len(tasks)})...")
                        QApplication.processEvents()

                    n = self._import_one(key, path)
                    summary.append(f"{key}: +{n}")
                    self.progress.setValue(i)
                    QApplication.processEvents()

            self.status_label.setText(
                "✅ Готово: " + ", ".join(summary))
            QMessageBox.information(
                self, "Успех",
                "Импорт завершён.\n\n" + "\n".join(summary))
            self._refresh_counts()
            self.accept()

        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(
                self, "Ошибка",
                f"Импорт не выполнен (транзакция откатана).\n\n{e}")

    @staticmethod
    def _read_table(path):
        """Читает Excel (.xlsx/.xls) или CSV (в т.ч. созданный в MySQL).

        Формат определяется по magic bytes, а не по расширению —
        это позволяет читать CSV-файлы с расширением .xls/.xlsx и наоборот.
        """
        if not path or not os.path.isfile(path):
            raise FileNotFoundError(f"Файл не найден: {path}")

        with open(path, 'rb') as f:
            head = f.read(8)

        # ─── Excel: OLE2 (xls) или ZIP (xlsx/xlsm) ───
        is_xls  = head.startswith(b'\xd0\xcf\x11\xe0')   # OLE2
        is_xlsx = head.startswith(b'PK\x03\x04')          # ZIP
        if is_xls or is_xlsx:
            try:
                return pd.read_excel(path)
            except Exception as e:
                # файл «похож» на Excel, но реально это CSV (редко, но бывает)
                print(f"[_read_table] read_excel failed for {path}: {e}; fallback to CSV")

        # ─── CSV (или файл, который не является настоящим Excel) ───
        mysql_nulls = ['\\N', 'NULL', 'null', 'None']
        encodings  = ('utf-8-sig', 'utf-8', 'cp1251', 'latin1')
        separators = (',', ';', '\t', '|')

        last_error = None
        best_df = None
        best_cols = 0

        for enc in encodings:
            for sep in separators:
                try:
                    df = pd.read_csv(
                        path,
                        sep=sep,
                        encoding=enc,
                        dtype=str,
                        quotechar='"',
                        skipinitialspace=True,
                        keep_default_na=True,
                        na_values=mysql_nulls,
                        engine='python',
                    )
                except Exception as e:
                    last_error = e
                    continue
                if df.shape[1] > 1:
                    return df
                if df.shape[1] > best_cols:
                    best_cols = df.shape[1]
                    best_df = df

        if best_df is not None:
            return best_df
        raise RuntimeError(
            f"Не удалось прочитать файл {os.path.basename(path)} ни как Excel, ни как CSV. "
            f"Последняя ошибка: {last_error}"
        )

    def _count_for(self, key):
        return {
            "regions": lambda: Region.select().count(),
            "cities": lambda: City.select().count(),
            "coaches": lambda: Coach.select().count(),
            "patronymics": lambda: Patronymic.select().count(),
            "players_full": lambda: Players_full.select().count(),
        }[key]()

    def _import_one(self, key, path):
        return {
            "regions": self._import_regions,
            "cities": self._import_cities,
            "coaches": self._import_coaches,
            "patronymics": self._import_patronymics,
            "players_full": self._import_players_full,
        }[key](path)

    # --------------------------------------------------------------
    # Импортёры
    # --------------------------------------------------------------
    def _import_regions(self, path):
        df = self._read_table(path)
        id_col    = self._find_column(df, "id", exact=True)
        name_col  = self._find_column(df, "субъект", "регион", "region",
                                    exclude_keywords=("_id",))
        n = 0
        for _, row in df.iterrows():
            name = str(row.get(name_col, "")).strip()
            if not name or name.lower() == "nan":
                continue
            raw_id = row.get(id_col) if id_col else None
            try:
                src_id = int(float(str(raw_id).strip())) if raw_id is not None else None
            except (TypeError, ValueError):
                src_id = None

            if src_id is not None:
                exists = Region.get_or_none(Region.id == src_id)
                if exists:
                    if exists.region != name:
                        print(f"[_import_regions] id={src_id} занят «{exists.region}», "
                            f"ожидалось «{name}» — создаём без id")
                        Region.get_or_create(region=name)
                        n += 1
                    continue
                Region.create(id=src_id, region=name)
                n += 1
            else:
                _, created = Region.get_or_create(region=name)
                if created:
                    n += 1
        return n

    def _import_coaches(self, path):
        df = self._read_table(path)

        # ─── колонки ───
        id_col    = self._find_column(df, "id", exact=True)
        coach_col = self._find_column(df, "тренер", "coach", exclude_keywords=("_id",))
        if coach_col is None:
            for c in df.columns:
                cl = str(c).lower().strip().lstrip('\ufeff')
                if cl != "id" and not cl.endswith("_id"):
                    coach_col = c
                    break
        if coach_col is None:
            raise ValueError("В файле тренеров не найдена колонка 'coach'")

        n = 0
        for _, row in df.iterrows():
            name = str(row.get(coach_col, "")).strip()
            if not name or name.lower() == "nan":
                continue

            # id из CSV (если есть)
            raw_id = row.get(id_col) if id_col else None
            try:
                src_id = int(float(str(raw_id).strip())) if raw_id is not None else None
            except (TypeError, ValueError):
                src_id = None

            if src_id is not None:
                # приоритет — точное совпадение по id
                exists = Coach.get_or_none(Coach.id == src_id)
                if exists:
                    if exists.coach != name:
                        # конфликт: по этому id уже другой тренер
                        print(f"[_import_coaches] id={src_id} занят "
                            f"«{exists.coach}», ожидалось «{name}» — создаём без id")
                        Coach.get_or_create(coach=name)
                        n += 1
                    continue
                # id свободен — создаём с исходным id
                Coach.create(id=src_id, coach=name)
                n += 1
            else:
                _, created = Coach.get_or_create(coach=name)
                if created:
                    n += 1
        return n

    def _import_patronymics(self, path):
        df = self._read_table(path)
        id_col  = self._find_column(df, "id", exact=True)
        pat_col = self._find_column(df, "отчество", "patronymic", exclude_keywords=("_id",))
        sex_col = self._find_column(df, "пол", "sex", exclude_keywords=("_id",))

        n = 0
        for _, row in df.iterrows():
            pat = str(row.get(pat_col, "")).strip() if pat_col else ""
            if not pat or pat.lower() == "nan":
                continue
            raw_sex = str(row.get(sex_col, "m")).strip().lower() if sex_col else "m"
            sex = "m" if raw_sex in ("м","муж","m","male") else "w"

            raw_id = row.get(id_col) if id_col else None
            try:
                src_id = int(float(str(raw_id).strip())) if raw_id is not None else None
            except (TypeError, ValueError):
                src_id = None

            if src_id is not None:
                exists = Patronymic.get_or_none(Patronymic.id == src_id)
                if exists:
                    if exists.patronymic != pat:
                        print(f"[_import_patronymics] id={src_id} занят "
                            f"«{exists.patronymic}», ожидалось «{pat}»")
                        Patronymic.get_or_create(patronymic=pat, sex=sex)
                        n += 1
                    continue
                Patronymic.create(id=src_id, patronymic=pat, sex=sex)
                n += 1
            else:
                _, created = Patronymic.get_or_create(patronymic=pat, sex=sex)
                if created:
                    n += 1
        return n

    def _import_cities(self, path):
        df = self._read_table(path)

        # ─── 1) Название города ───
        city_col = self._find_column(
            df, "город", "city", "city_name",
            exclude_keywords=("_id", "id ", "region"),
        )
        if city_col is None:
            # мягкий fallback: первая не-id колонка
            for c in df.columns:
                cl = str(c).lower().strip().lstrip('\ufeff')
                if cl != "id" and not cl.endswith("_id"):
                    city_col = c
                    break
        if city_col is None:
            raise ValueError("В файле не найдена колонка с названием города")

        # ─── 2) Название региона (приоритет) ───
        region_name_col = self._find_column(
            df, "регион", "субъект", "region",
            exclude_keywords=("_id",),
        )

        # ─── 3) FK региона (fallback) ───
        region_id_col = self._find_column(
            df, "region_id", "region id",
            exact=False,
        )
        # точное совпадение на всякий случай
        if region_id_col is None:
            region_id_col = self._find_column(
                df, "region_id", "region id", exact=False,
            )

        if region_name_col is None and region_id_col is None:
            raise ValueError("В файле не найдена ни колонка региона, ни region_id")

        n = 0
        skipped_no_region = 0

        for _, row in df.iterrows():
            city_name = str(row.get(city_col, "")).strip()
            if not city_name or city_name.lower() == "nan":
                continue

            # ─── регион: сначала по имени, потом по id ───
            region_obj = None
            if region_name_col:
                rn = str(row.get(region_name_col, "")).strip()
                if rn and rn.lower() != "nan":
                    region_obj, _ = Region.get_or_create(region=rn)

            if region_obj is None and region_id_col:
                raw = row.get(region_id_col)
                try:
                    rid = int(float(str(raw).strip()))
                except (TypeError, ValueError):
                    rid = None
                if rid is not None:
                    region_obj = Region.get_or_none(Region.id == rid)

            if region_obj is None:
                skipped_no_region += 1
                continue

            _, created = City.get_or_create(
                city=city_name, region_id=region_obj.id
            )
            if created:
                n += 1

        if skipped_no_region:
            print(f"[_import_cities] пропущено (регион не найден): {skipped_no_region}")

        return n

    def _import_players_full(self, path):
        df = self._read_table(path)
        cmap = {}
        for c in df.columns:
            cl = str(c).lower().strip().lstrip('\ufeff')

            # ─── ФИО ───
            if cl in ("фио", "fio", "player", "спортсмен", "name", "фио_спортсмена"):
                cmap.setdefault("player", c)
            # ─── дата рождения ───
            elif cl in ("bday", "birth_date", "дата_рождения", "датарождения") \
                    or ("дата" in cl and "рожд" in cl):
                cmap.setdefault("bday", c)
            # ─── город ───
            elif cl in ("city", "город"):
                cmap.setdefault("city", c)
            # ─── регион ───
            elif cl in ("region", "регион", "субъект", "субъект_рф"):
                cmap.setdefault("region", c)
            # ─── разряд ───
            elif cl in ("razryad", "разряд", "category", "rank"):
                cmap.setdefault("razryad", c)
            # ─── тренер (текст) ───
            elif cl in ("coach", "тренер", "coach_name"):
                cmap.setdefault("coach", c)
            # ─── тренер (FK id) ───
            elif cl in ("coach_id",):
                cmap.setdefault("coach_id", c)
            # ─── отчество (текст) ───
            elif cl in ("patronymic", "отчество"):
                cmap.setdefault("patronymic", c)
            # ─── отчество (FK id) ───
            elif cl in ("patronymic_id",):
                cmap.setdefault("patronymic_id", c)
            # ─── пол ───
            elif cl in ("sex", "gender", "пол"):
                cmap.setdefault("sex", c)

        for req in ("player", "bday", "city", "region"):
            if req not in cmap:
                raise ValueError(
                    f"В Players_full не найдена колонка «{req}»")

        n = 0
        for _, row in df.iterrows():
            fio = str(row.get(cmap["player"], "")).strip()
            if not fio or fio == "nan":
                continue

            bday_raw = row.get(cmap["bday"])
            if pd.isna(bday_raw):
                continue
            try:
                if isinstance(bday_raw, (pd.Timestamp, datetime)):
                    bday = bday_raw.date()
                else:
                    bday = pd.to_datetime(bday_raw).date()
            except Exception:
                continue

            city = str(row.get(cmap["city"], "")).strip()
            region = str(row.get(cmap["region"], "")).strip()
            if not city or city == "nan" or not region or region == "nan":
                continue
#=========================
            razryad = (str(row.get(cmap["razryad"], "")).strip()
                       if "razryad" in cmap else "")
            if razryad == "nan":
                razryad = ""

            # ─── отчество: сначала текст, потом FK ───
            # ─── отчество ───
            patr_name = ""
            if "patronymic" in cmap:
                pn = str(row.get(cmap["patronymic"], "")).strip()
                if pn and pn.lower() != "nan" and not pn.replace(" ", "").replace(".", "").replace("-", "").isdigit():
                    patr_name = pn
                elif pn and pn.replace(" ", "").replace(".", "").replace("-", "").isdigit():
                    print(f"[_import_players_full] {fio}: числовое отчество '{pn}' — пропущено")

            patr_id = None
            if patr_name:
                p, _ = Patronymic.get_or_create(
                    patronymic=patr_name,
                    defaults={"sex": "m" if sex == "man" else "w"})
                patr_id = p.id
            elif "patronymic_id" in cmap:
                raw = row.get(cmap["patronymic_id"])
                try:
                    pid = int(float(str(raw).strip()))
                except (TypeError, ValueError):
                    pid = None
                if pid is not None:
                    p = Patronymic.get_or_none(Patronymic.id == pid)
                    if p:
                        patr_id = p.id

            if patr_id is None:
                patr_id = self._get_or_create_empty_patronymic(sex)


            # ─── тренер ───
            coach_name = ""
            if "coach" in cmap:
                cn = str(row.get(cmap["coach"], "")).strip()
                if cn and cn.lower() != "nan" and not cn.replace(" ", "").replace(".", "").replace("-", "").isdigit():
                    coach_name = cn
                elif cn and cn.replace(" ", "").replace(".", "").replace("-", "").isdigit():
                    print(f"[_import_players_full] {fio}: числовой тренер '{cn}' — пропущено")

            coach_id = None
            if coach_name:
                c, _ = Coach.get_or_create(coach=coach_name)
                coach_id = c.id
            elif "coach_id" in cmap:
                raw = row.get(cmap["coach_id"])
                try:
                    cid = int(float(str(raw).strip()))
                except (TypeError, ValueError):
                    cid = None
                if cid is not None:
                    c = Coach.get_or_none(Coach.id == cid)
                    if c:
                        coach_id = c.id

            if coach_id is None:
                coach_id = self._get_or_create_empty_coach()


            # ─── пол ───
            sex_raw = (str(row.get(cmap["sex"], "m")).strip().lower()
                    if "sex" in cmap else "m")
            if sex_raw in ("м", "муж", "m", "male", "man"):
                sex = "man"
            elif sex_raw in ("ж", "жен", "w", "f", "female", "woman"):
                sex = "woman"
            else:
                sex = "man"

         # ─── дубликат? ───
            if Players_full.get_or_none(
                (Players_full.player == fio) &
                (Players_full.bday == bday)
            ):
                continue

            Players_full.create(
                player=fio, bday=bday, city=city, region=region,
                razryad=razryad, coach_id=coach_id,
                patronymic_id=patr_id, sex=sex,
            )
            n += 1
# ================
        return n
    # ─── Обратная совместимость: старое имя класса ───
InitialDataImportDialog = ReferenceDataImportDialog