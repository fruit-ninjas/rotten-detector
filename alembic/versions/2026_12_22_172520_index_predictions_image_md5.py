"""index predictions image md5

Revision ID: 199eb1b6c26d
Revises: 019ef45f5083
Create Date: 2026-12-22 17:25:20.245614

"""

from typing import Sequence, Union

from alembic import op

revision: str = "199eb1b6c26d"
down_revision: Union[str, Sequence[str], None] = "019ef45f5083"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        op.f("ix_predictions_image_md5"),
        "predictions",
        ["image_md5"],
        unique=False,
        if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_predictions_image_md5"),
        table_name="predictions",
        if_exists=True,
    )
