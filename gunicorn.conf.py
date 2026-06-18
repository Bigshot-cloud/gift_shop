import multiprocessing

workers = multiprocessing.cpu_count() * 2 + 1
threads = 4
bind = '0.0.0.0:8000'
worker_class = 'gthread'
max_requests = 1000
max_requests_jitter = 50
timeout = 120
accesslog = '-'  # stdout
errorlog = '-'   # stderr
loglevel = 'info'
raw_env = [
    'DJANGO_SETTINGS_MODULE=config.settings_production',
]
