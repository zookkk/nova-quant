from celery import Celery, schedules
from .config import settings

# ============== 任务配置常量 ==============
TASK_TIME_LIMIT = 600  # 10 分钟，任务最大执行时间
EVENT_COLLECTION_RETRY_DELAY = 120  # 2 分钟，事件采集重试延迟
FULL_SYNC_RETRY_DELAY = 300  # 5 分钟，全量同步重试延迟

app = Celery(
    'quant_worker',
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=['src.tasks']
)

app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='Asia/Shanghai',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=TASK_TIME_LIMIT,
)

# Celery Beat 定时任务调度配置
app.conf.beat_schedule = {
    # 每日 9:00 采集宏观数据
    'collect-macro-daily': {
        'task': 'src.tasks.collect_macro',
        'schedule': schedules.crontab(hour=9, minute=0),
    },
    # 每日 18:00 采集事件数据
    'collect-events-daily': {
        'task': 'src.tasks.collect_events',
        'schedule': schedules.crontab(hour=18, minute=0),
    },
    # 每日 18:30 更新行情数据
    'update-daily-data': {
        'task': 'src.tasks.update_all_daily_data',
        'schedule': schedules.crontab(hour=18, minute=30),
    },
    # 每日 3:00 同步交易日历
    'sync-trading-calendar': {
        'task': 'src.tasks.sync_trading_calendar',
        'schedule': schedules.crontab(hour=3, minute=0),
    },
    # 每周日 2:00 执行全量同步
    'full-sync-weekly': {
        'task': 'src.tasks.full_sync_kg',
        'schedule': schedules.crontab(hour=2, minute=0, day_of_week=0),
    },
}
