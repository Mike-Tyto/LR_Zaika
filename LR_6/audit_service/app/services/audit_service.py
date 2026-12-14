import logging
class AuditService:
    def __init__(self,repo): self.repo=repo
    def record(self,event):
        result=self.repo.add(event); logging.info("Аудит записан: %s",result); return result
