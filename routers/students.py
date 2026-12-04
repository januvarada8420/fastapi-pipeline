from typing import Optional
from fastapi import APIRouter, HTTPException, Depends
from pymongo import ASCENDING
from bson import ObjectId
from database import students_collection
from schemas import Student, StudentUpdate
from dependencies import verify_token, format_doc

router = APIRouter(prefix="/students", tags=["Students"])


@router.post("/", status_code=201)
def create_student(student: Student, username: str = Depends(verify_token)):
    student_dict = student.model_dump()
    try:
        students_collection.insert_one(student_dict)
    except Exception:
        raise HTTPException(status_code=400, detail="Student ID already exists")
    return {"message": "Student created", "student": format_doc(student_dict)}


@router.get("/")
def get_students(
    skip:    int          = 0,
    limit:   int          = 10,
    grade:   Optional[str]= None,
    sort_by: str          = "name",
    username: str = Depends(verify_token)
):
    filter_query = {"grade": grade} if grade else {}
    total  = students_collection.count_documents(filter_query)
    cursor = students_collection.find(filter_query).sort(sort_by, ASCENDING).skip(skip).limit(limit)
    return {"total": total, "skip": skip, "limit": limit, "students": [format_doc(s) for s in cursor]}


@router.get("/stats/grades")
def grade_summary(username: str = Depends(verify_token)):
    pipeline = [
        {"$group": {"_id": "$grade", "count": {"$sum": 1}}},
        {"$sort":  {"_id": ASCENDING}}
    ]
    result = list(students_collection.aggregate(pipeline))
    return {"grade_summary": [{"grade": r["_id"], "count": r["count"]} for r in result]}


@router.get("/{student_id}")
def get_student(student_id: str, username: str = Depends(verify_token)):
    if not ObjectId.is_valid(student_id):
        raise HTTPException(status_code=404, detail="Invalid Object ID")
    record = students_collection.find_one({"_id": ObjectId(student_id)})
    if not record:
        raise HTTPException(status_code=404, detail="Student not found")
    return format_doc(record)


@router.put("/{student_id}")
def update_student(student_id: str, student: Student, username: str = Depends(verify_token)):
    result = students_collection.find_one_and_update(
        {"student_id": student_id}, {"$set": student.model_dump()}, return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Student not found")
    return {"message": "Student updated", "student": format_doc(result)}


@router.patch("/{student_id}")
def partial_update_student(student_id: str, student: StudentUpdate, username: str = Depends(verify_token)):
    updates = student.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No fields provided to update")
    result = students_collection.find_one_and_update(
        {"student_id": student_id}, {"$set": updates}, return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Student not found")
    return {"message": "Student partially updated", "student": format_doc(result)}


@router.delete("/{student_id}")
def delete_student(student_id: str, username: str = Depends(verify_token)):
    result = students_collection.find_one_and_delete({"student_id": student_id})
    if not result:
        raise HTTPException(status_code=404, detail="Student not found")
    return {"message": f"Student '{student_id}' deleted"}
