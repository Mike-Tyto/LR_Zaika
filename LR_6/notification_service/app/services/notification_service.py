import logging
class NotificationService:
    def __init__(self,repo): self.repo=repo
    def process(self,event):
        result=self.repo.add(event); logging.info("Уведомление сохранено: %s",result); return result
