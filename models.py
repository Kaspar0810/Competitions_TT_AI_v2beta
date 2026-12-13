from peewee import *
from peewee import MySQLDatabase

# Создаём db с дефолтными параметрами — дальше init_from_config() переопределит
db = MySQLDatabase("mysql_db", user="root", password="db_pass",
                    host="localhost", port=3306)

def init_from_config():
    """Пересоздаёт параметры db из db_config.json (без пересоздания объекта)."""
    try:
        from db_setup import load_db_config
        cfg = load_db_config()
        db.init(
            cfg["database"],
            user=cfg["user"],
            password=cfg["password"],
            host=cfg["host"],
            port=cfg["port"],
        )
    except Exception as e:
        print(f"init_from_config: {e}")


# Загружаем конфиг при импорте, если файл существует
try:
    init_from_config()
except Exception:
    pass

def update_db_credentials(user, password, host='localhost', port=3306, database='mysql_db'):
    db.init(database, user=user, password=password, host=host, port=port)

class BaseModel(Model):
    id = PrimaryKeyField()

    class Meta:
        database = db

class Coach(BaseModel):
    coach = CharField()

    class Meta:
        db_table = "coachs"
        order_by = "coach"

class R_list_m(BaseModel):
    r_number = IntegerField()
    r_list = IntegerField()
    r_fname = CharField(50)
    r_bithday = DateField(20)
    r_city = CharField()
    r_region = CharField()
    r_district = CharField()
    class Meta:
        db_table = "r_lists_m"
        order_by = "r_fname"

class R_list_d(BaseModel):
    r_number = IntegerField()
    r_list = IntegerField()
    r_fname = CharField(50)
    r_bithday = DateField()
    r_city = CharField()
    r_region = CharField()
    r_district = CharField()

    class Meta:
        db_table = "r_lists_d"
        order_by = "r_fname"

class R1_list_m(BaseModel):
    r1_number = IntegerField()
    r1_list = IntegerField()
    r1_fname = CharField(50)
    r1_bithday = DateField()
    r1_city = CharField()
    r1_region = CharField(100)
    r1_district = CharField()
    class Meta:
        db_table = "r1_lists_m"
        order_by = "r1_fname"

class R1_list_d(BaseModel):
    r1_number = IntegerField()
    r1_list = IntegerField()
    r1_fname = CharField(50)
    r1_bithday = DateField()
    r1_city = CharField()
    r1_region = CharField(100)
    r1_district = CharField()
    class Meta:
        db_table = "r1_lists_d"
        order_by = "r1_fname"

class Region(BaseModel):
    region = CharField()

    class Meta:
        db_table = "regions"
        order_by = "region"

class City(BaseModel):
    city = CharField()
    region_id = ForeignKeyField(Region)

    class Meta:
        db_table = "cities"
        order_by = "city"

class Title(BaseModel):
    name = CharField()
    sredi = CharField()
    vozrast = CharField()
    data_start = DateField()
    data_end = DateField()
    mesto = CharField(20)
    referee = CharField()
    kat_ref = CharField(10)
    secretary = CharField()
    kat_sec = CharField(10)
    full_name_comp = CharField()
    pdf_comp = BlobField()
    short_name_comp = CharField()
    tab_enabled = CharField()
    r_date = CharField()
    vid_turnira = CharField(15)
    notes = TextField(null=True, default='')  # Заметки о соревновании
    table_on_comp = IntegerField(null=True, default=0)   # количество столов
    time_on_match = IntegerField(null=True, default=15)  # время на матч (минуты)

    class Meta:
        db_table = "titles"

class Patronymic(BaseModel):
    patronymic = CharField(45)
    sex = CharField(45)
    def save(self, *args, **kwargs):
            # защita от числовых отчеств
            if self.patronymic and str(self.patronymic).strip().isdigit():
                raise ValueError(
                    f"Patronymic.patronymic не может быть числом: {self.patronymic!r}")
            return super().save(*args, **kwargs)
    
    class Meta:
        db_table = "patronymic"
        order_by = "patronymic" 

class Player(BaseModel):
    player = CharField(50)    
    bday = DateField()
    rank = IntegerField()
    city = CharField(null=True)
    region = CharField()
    razryad = CharField()
    coach_id = ForeignKeyField(Coach)
    mesto = IntegerField(null=True)
    fio = CharField()
    fio_city = CharField()
    title_id = ForeignKeyField(Title)
    pay_rejting = CharField(50)
    comment = CharField()
    application = CharField(30)
    patronymic_id = ForeignKeyField(Patronymic)
    sex = CharField(10)
   # NEW: True → участвует только в парах (в одиночную жеребьёвку не попадает)
    only_pairs = BooleanField(null=False, default=False, column_name='only_pairs')
    
    class Meta:
        db_table = "players"
        order_by = "rank"

class Players_full(BaseModel):
        player = CharField(50)    
        bday = DateField()
        city = CharField()
        region = CharField()
        razryad = CharField()
        coach_id = ForeignKeyField(Coach)
        patronymic_id = ForeignKeyField(Patronymic)
        sex = CharField(10)

        class Meta:
            db_table = "players_full"
            order_by = "player"

class System(BaseModel):
    title_id = ForeignKeyField(Title)
    total_athletes = IntegerField()
    total_group = IntegerField()
    max_player = IntegerField(null=True)
    stage = CharField()
    type_table = CharField(30)
    page_vid = CharField()
    label_string = CharField()
    kol_game_string = CharField()
    choice_flag = BooleanField()
    score_flag = IntegerField()
    visible_game = BooleanField()
    stage_exit = CharField(100)
    mesta_exit = IntegerField()
    no_game = CharField(15)
    sex = CharField(10)

    class Meta:
        db_table = "system"

class Players_double(BaseModel):
    player_1 = CharField(50)
    region_1 = CharField()
    r_1 = IntegerField(10)
    player_2 = CharField(50)
    region_2 = CharField()
    r_2 = IntegerField(10)
    region_main = CharField(50)
    r_sum = IntegerField(10)
    double_vid = CharField(10)
    title_id = ForeignKeyField(Title)
    para_full = CharField(100)
    posev = IntegerField()
    mesto = IntegerField()
    para_shot = CharField()

    class Meta:
        db_tables = "players_double"
        order_by = "r_sum"

class Choice(BaseModel):

    player_choice = ForeignKeyField(Player)
    family = CharField()
    region = CharField()
    coach = CharField()
    rank = IntegerField()
    basic = CharField(null=True)
    group = CharField(null=True)
    posev_group = IntegerField(null=True)
    mesto_group = IntegerField(null=True)
    semi_final = IntegerField(null=True)
    sf_group = CharField(null=True)
    posev_sf = IntegerField(null=True)
    mesto_semi_final = IntegerField(null=True)
    final = CharField(null=True)
    posev_final = IntegerField(null=True)
    mesto_final = IntegerField(null=True)
    super_final = CharField(null=True)
    title_id = ForeignKeyField(Title)
    sex = CharField(10)

    class Meta:
        db_table = "choices"

class Delete_player(BaseModel):
    player = CharField()
    bday = DateField()
    rank = IntegerField()
    city = CharField()
    region = CharField()
    razryad = CharField(10)
    coach_id = ForeignKeyField(Coach)
    full_name = CharField()
    title_id = ForeignKeyField(Title)
    pay_rejting = CharField(50)
    comment = CharField()
    patronymic_id = IntegerField()
    sex = CharField(10)

    class Meta:
        db_table = "delete_players"

class Result(BaseModel):
    system_stage = CharField()
    number_group = CharField()
    tours = CharField()
    player1 = CharField()
    player2 = CharField()
    winner = CharField(null=True)
    points_win = IntegerField(null=True)
    score_in_game = CharField(null=True)
    score_win = CharField(null=True)
    loser = CharField(null=True)
    points_loser = IntegerField(null=True)
    score_loser = CharField(null=True)
    title_id = ForeignKeyField(Title)
    round = CharField(20, null=True)
    system_id = ForeignKeyField(System)
    sex = CharField(10)
    schedule_date = DateField(null=True)
    schedule_time = TimeField(null=True)
    schedule_table = CharField(null=True)
    stage_net = CharField(15, null=True)
    
    class Meta:
        db_table = "results"
        opder_by = "id"

class Referee(BaseModel):
    family = CharField()
    city = CharField()
    category = CharField(15)
    signature = BlobField(null=True)

    class Meta:
        db_table = "referees"
        order_by = "family"

class Team(BaseModel):
    team_name = CharField(70)    
    region = CharField(null=True)
    coach_team = CharField(null=True)
    r_sum = IntegerField(default=0)
    
    # Для внешних ключей явно указываем column_name
    title_id = ForeignKeyField(Title, column_name='title_id', null=True)
    id_pl1 = ForeignKeyField(Player, column_name='id_pl1', null=True)
    r_pl1 = IntegerField(default=0)
    id_pl2 = ForeignKeyField(Player, column_name='id_pl2', null=True)
    r_pl2 = IntegerField(default=0)
    id_pl3 = ForeignKeyField(Player, column_name='id_pl3', null=True)
    r_pl3 = IntegerField(default=0)
    id_pl4 = ForeignKeyField(Player, column_name='id_pl4', null=True)
    r_pl4 = IntegerField(default=0)
    id_pl5 = ForeignKeyField(Player, column_name='id_pl5', null=True)
    r_pl5 = IntegerField(default=0)
    team_full = CharField(null=True)
    team_sex = CharField(10)

    class Meta:
        db_table = "teams"
        order_by = "r_sum"
        indexes = (
        (('id_pl1',), False),  # обычный индекс
        (('id_pl2',), False),
        (('id_pl3',), False),
        (('id_pl4',), False),
        (('id_pl5',), False),
    )

class Choice_Team(BaseModel):
    team_choice = ForeignKeyField(Team)
    team_name = CharField()
    team_region = CharField(null=True)
    team_coach = CharField()
    rank = IntegerField()
    basic = CharField(null=True)
    group = CharField(null=True)
    posev_group = IntegerField(null=True)
    mesto_group = IntegerField(null=True)
    final = CharField(null=True)
    posev_final = IntegerField(null=True)
    mesto_final = IntegerField(null=True)
    title_id = ForeignKeyField(Title)
    team_full = CharField(null=True)
    team_sex = CharField(10)

    class Meta:
        db_table = "choice_teams"
    
class Game_list(BaseModel):
    number_group = CharField()
    rank_num_player = IntegerField()
    player_group = ForeignKeyField(Player)
    system_id = ForeignKeyField(System)
    title_id = ForeignKeyField(Title)
    sex = CharField(10)
    player_double_id = ForeignKeyField(Players_double)
    team_id = ForeignKeyField(Team)

    class Meta:
        db_table = "game_lists"
        order_by = "number_group"

class Choice_double_player(BaseModel):
    double_player = CharField(50)
    region = CharField(25)
    r_sum = IntegerField()
    posev = IntegerField()
    mesto_final = IntegerField()
    vid_para = CharField(15)
    title_id = ForeignKeyField(Title)
    player_double_id = ForeignKeyField(Players_double)
  

    class Meta:
        db_table = "choice_double_players"
        order_by = "r_sum"

class GskMember(BaseModel):
    title = ForeignKeyField(Title, backref='gsk_members')
    referee = ForeignKeyField(Referee, backref='gsk_entries')
    position = CharField(max_length=50)  # должность: 'Зам. Гл. судьи', 'Зам. Гл. секретаря', 'Ведущий судья', 'Судья', 'Секретарь'

    class Meta:
        db_table = "gsk_members"

class Plan(BaseModel):
    """План размещения встреч по дням/времени/столам."""
    title_id       = ForeignKeyField(Title, backref='plans')
    res_id         = ForeignKeyField(Result, backref='plan_entries')
    schedule_date  = DateField()
    schedule_time  = TimeField()
    schedule_table = IntegerField()          # номер стола (1..N)
    sex            = CharField(10)           # man / woman / mix
    order_index    = IntegerField(default=0) # порядок внутри ячейки

    class Meta:
        db_table = "plans"
        indexes = (
            (('title_id',), False),
        )

# def migrate_create_plans_table():
#     """Создаёт таблицу plans, если её нет. Идемпотентно."""
#     from models import db
#     try:
#         if not Plan.table_exists():
#             db.create_tables([Plan])
#             print("migrate_create_plans_table: таблица plans создана")
#         else:
#             print("migrate_create_plans_table: таблица plans уже существует")
#     except Exception as e:
#         print(f"migrate_create_plans_table: {e}")
# Функция для подключения к БД

def cleanup_orphan_plans():
    """Удаляет Plan-записи, чей Result уже не существует."""
    from models import db, Plan
    try:
        db.execute_sql("""
            DELETE p FROM plans p
            LEFT JOIN results r ON r.id = p.res_id
            WHERE r.id IS NULL
        """)
        print("cleanup_orphan_plans: ok")
    except Exception as e:
        print(f"cleanup_orphan_plans: {e}")

def connect_db():
    """
    Подключение к БД.
    Если база не создана — не падаем «Unknown database»,
    а логируем и пробрасываем дальше, чтобы main() успел показать диалог.
    """
    # migrate_create_plans_table()
    if db.is_closed():
        try:
            db.connect(reuse_if_open=True)
        except Exception as e:
            print(f"[connect_db] {type(e).__name__}: {e}")
            raise
    return db


def close_db():
    if not db.is_closed():
        db.close()