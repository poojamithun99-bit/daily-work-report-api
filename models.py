from sqlalchemy import Column, Integer, String, Date, ForeignKey
from database import Base


# Report table
class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(String, nullable=False)

    work_date = Column(Date, nullable=False)

    description = Column(String, nullable=False)


# Uploaded files table
class ReportFile(Base):
    __tablename__ = "report_files"

    id = Column(Integer, primary_key=True, index=True)

    report_id = Column(
        Integer,
        ForeignKey("reports.id"),
        nullable=False
    )

    filename = Column(String, nullable=False)

    file_path = Column(String, nullable=False)

    content_type = Column(String, nullable=False)

    size = Column(Integer, nullable=False)