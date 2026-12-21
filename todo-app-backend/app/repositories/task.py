from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.category import CategoryORM
from app.models.task import TaskORM
from app.models.workspace_member import WorkspaceMemberORM


class TaskRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_tasks_all(
            self,
            workspace_id: str,
            completed: bool | None = None,
            priority: str | None = None,
            assignee_id: str | None = None,
            category_id: str | None = None,
            due_before: date | None = None,
            due_after: date | None = None,
            search: str | None = None,
            limit: int = 50,
            offset: int = 0,
    ) -> list[TaskORM]:
        statement = select(TaskORM).where(
            TaskORM.workspace_id == workspace_id
        )

        if completed is not None:
            statement = statement.where(TaskORM.completed == completed)

        if priority is not None:
            statement = statement.where(TaskORM.priority == priority)

        if assignee_id is not None:
            statement = statement.where(TaskORM.assignee_id == assignee_id)

        if category_id is not None:
            statement = statement.where(TaskORM.category_id == category_id)

        if due_before is not None:
            statement = statement.where(TaskORM.due_date <= due_before)

        if due_after is not None:
            statement = statement.where(TaskORM.due_date >= due_after)

        if search:
            statement = statement.where(
                TaskORM.title.ilike(f"%{search.strip()}%")
            )

        statement = (
            statement
            .order_by(
                TaskORM.due_date.asc().nulls_last(),
                TaskORM.id.asc(),
            )
            .limit(limit)
            .offset(offset)
        )

        return self.db.scalars(statement).all()

    def get_task_summary(
            self,
            workspace_id: str,
    ) -> tuple[int, int, int]:
        statement = select(
            func.count(TaskORM.id),
            func.count(TaskORM.id).filter(
                TaskORM.completed.is_(False)
            ),
            func.count(TaskORM.id).filter(
                TaskORM.completed.is_(True)
            ),
        ).where(
            TaskORM.workspace_id == workspace_id
        )

        total, active, completed = self.db.execute(statement).one()
        return total, active, completed

    def get_task_by_id(
            self,
            task_id: str,
            workspace_id: str,
    ) -> TaskORM | None:
        statement = select(TaskORM).where(
            TaskORM.id == task_id,
            TaskORM.workspace_id == workspace_id,
        )
        return self.db.scalar(statement)

    def is_workspace_member(
            self,
            workspace_id: str,
            user_id: str,
    ) -> bool:
        statement = select(WorkspaceMemberORM.id).where(
            WorkspaceMemberORM.workspace_id == workspace_id,
            WorkspaceMemberORM.user_id == user_id,
        )
        return self.db.scalar(statement) is not None

    def get_category_by_id(
            self,
            category_id: str,
            workspace_id: str,
    ) -> CategoryORM | None:
        statement = select(CategoryORM).where(
            CategoryORM.id == category_id,
            CategoryORM.workspace_id == workspace_id,
        )
        return self.db.scalar(statement)

    def create_task(
            self,
            title: str,
            workspace_id: str,
            created_by_id: str,
            description: str | None = None,
            due_date: date | None = None,
            priority: str = "medium",
            category_id: str | None = None,
            assignee_id: str | None = None,
    ) -> TaskORM:
        new_task = TaskORM(
            title=title,
            completed=False,
            workspace_id=workspace_id,
            created_by_id=created_by_id,
            description=description,
            due_date=due_date,
            priority=priority,
            category_id=category_id,
            assignee_id=assignee_id,
        )
        self.db.add(new_task)
        return new_task

    def delete_task(self, task: TaskORM) -> None:
        self.db.delete(task)
