import os
import signal
import time
from django.core.management.base import BaseCommand
from django.core.management import call_command

class Command(BaseCommand):
    help="Single scheduler process; external work is opt-in."
    def handle(self,*args,**kwargs):
        running=True
        def stop(*_):
            nonlocal running
            running=False
        signal.signal(signal.SIGTERM,stop)
        signal.signal(signal.SIGINT,stop)
        next_run=0
        while running:
            if time.monotonic()>=next_run:
                next_run=time.monotonic()+60
                for flag,command,limit in [
                    ("SEND_NOTIFICATIONS_ENABLED","send_notifications",20),
                    ("RECONCILE_UAT_ENABLED","reconcile_payment_intents",10),
                ]:
                    if not running:break
                    if os.getenv(flag)=="1":
                        try:call_command(command,limit=limit)
                        except Exception:
                            self.stderr.write(f"{command}: attention required (inspect private records)")
            time.sleep(1)
