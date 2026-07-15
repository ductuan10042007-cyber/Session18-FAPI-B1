from fastapi import FastAPI
from fastapi import HTTPException
from fastapi import Depends
from fastapi import status

from sqlalchemy.orm import Session

from database import SessionLocal
from database import engine

import models
import schemas

models.Base.metadata.create_all(bind=engine)

app = FastAPI()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.post(
    "/enrollments",
    response_model=schemas.EnrollmentResponse,
    status_code=status.HTTP_201_CREATED
)
def create_enrollment(
    enrollment: schemas.EnrollmentCreate,
    db: Session = Depends(get_db)
):

    student = db.query(models.Student).filter(
        models.Student.id == enrollment.student_id
    ).first()

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    course = db.query(models.Course).filter(
        models.Course.id == enrollment.course_id
    ).first()

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    if student.status != "ACTIVE":
        raise HTTPException(
            status_code=400,
            detail="Student is inactive"
        )

    if course.status != "OPEN":
        raise HTTPException(
            status_code=400,
            detail="Course is closed"
        )

    existed = db.query(models.Enrollment).filter(
        models.Enrollment.student_id == enrollment.student_id,
        models.Enrollment.course_id == enrollment.course_id
    ).first()

    if existed:
        raise HTTPException(
            status_code=400,
            detail="Student already enrolled"
        )

    total = db.query(models.Enrollment).filter(
        models.Enrollment.course_id == enrollment.course_id
    ).count()

    if total >= course.max_students:
        raise HTTPException(
            status_code=400,
            detail="Course is full"
        )

    new_enrollment = models.Enrollment(
        student_id=enrollment.student_id,
        course_id=enrollment.course_id
    )

    db.add(new_enrollment)
    db.commit()
    db.refresh(new_enrollment)

    return new_enrollment


@app.get("/students/{student_id}/courses")
def get_student_courses(
    student_id: int,
    db: Session = Depends(get_db)
):

    student = db.query(models.Student).filter(
        models.Student.id == student_id
    ).first()

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    courses = []

    for enrollment in student.enrollments:
        courses.append({
            "id": enrollment.course.id,
            "name": enrollment.course.name
        })

    return {
        "student_id": student.id,
        "full_name": student.full_name,
        "courses": courses
    }