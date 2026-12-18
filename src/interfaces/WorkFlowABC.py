from abc import ABC,abstractmethod
from typing import Any
class IWorkFlow(ABC):

    @abstractmethod
    def create_graph(self, *args, **kwargs) -> Any:
        """
        建工作流
        """
        pass
class CWorkFlow(ABC):
    @staticmethod
    @abstractmethod
    def create_workflow(*args,**kwargs)->None:
        pass






