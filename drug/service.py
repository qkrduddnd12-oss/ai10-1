import logging
from drug.models import Drug
from drug.repository import DrugRepository
from drug.schemas import DrugItem

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DrugService:

    def __init__(self, repository: DrugRepository):
        self.repository = DrugRepository

    def get_drug_metadata(self, request: DrugRepository) -> DrugItem:
        todo_list = self.repository.get_drug_metadata(request)
        return DrugItem()
    