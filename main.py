from fastapi import FastAPI, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from datetime import datetime, timezone

from database import Base, engine, get_db
from models import BoardingSlot
from schemas import (
    BoardingSlotCreate,
    BoardingSlotUpdate,
    BoardingSlotResponse,
)

Base.metadata.create_all(bind=engine)

app = FastAPI()


def response(status_code, message, error, data, path):
    return {
        "statusCode": status_code,
        "message": message,
        "error": error,
        "data": data,
        "path": path,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@app.post("/boarding-slots")
def create_slot(
    slot: BoardingSlotCreate,
    request: Request,
    db: Session = Depends(get_db)
):
    try:
        exists = db.query(BoardingSlot).filter(
            BoardingSlot.slot_number == slot.slot_number
        ).first()

        if exists:
            raise HTTPException(
                status_code=400,
                detail="Slot number already exists"
            )

        new_slot = BoardingSlot(**slot.model_dump())

        db.add(new_slot)
        db.commit()
        db.refresh(new_slot)

        return response(
            201,
            "Thêm khoang lưu trú thành công",
            None,
            BoardingSlotResponse.model_validate(new_slot).model_dump(),
            request.url.path
        )

    except HTTPException:
        db.rollback()
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(500, "Database Error")


@app.get("/boarding-slots")
def get_all_slots(
    request: Request,
    db: Session = Depends(get_db)
):
    slots = db.query(BoardingSlot).all()

    data = [
        BoardingSlotResponse.model_validate(slot).model_dump()
        for slot in slots
    ]

    return response(
        200,
        "Lấy danh sách thành công",
        None,
        data,
        request.url.path
    )


@app.get("/boarding-slots/{slot_id}")
def get_slot(
    slot_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    slot = db.query(BoardingSlot).filter(
        BoardingSlot.id == slot_id
    ).first()

    if not slot:
        raise HTTPException(404, "Boarding slot not found")

    return response(
        200,
        "Lấy chi tiết thành công",
        None,
        BoardingSlotResponse.model_validate(slot).model_dump(),
        request.url.path
    )


@app.put("/boarding-slots/{slot_id}")
def update_slot(
    slot_id: int,
    update: BoardingSlotUpdate,
    request: Request,
    db: Session = Depends(get_db)
):
    try:
        slot = db.query(BoardingSlot).filter(
            BoardingSlot.id == slot_id
        ).first()

        if not slot:
            raise HTTPException(404, "Boarding slot not found")

        data = update.model_dump(exclude_unset=True)

        if "slot_number" in data:
            exists = db.query(BoardingSlot).filter(
                BoardingSlot.slot_number == data["slot_number"],
                BoardingSlot.id != slot_id
            ).first()

            if exists:
                raise HTTPException(
                    400,
                    "Slot number already exists"
                )

        for key, value in data.items():
            setattr(slot, key, value)

        db.commit()
        db.refresh(slot)

        return response(
            200,
            "Cập nhật khoang lưu trú thành công",
            None,
            BoardingSlotResponse.model_validate(slot).model_dump(),
            request.url.path
        )

    except HTTPException:
        db.rollback()
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(500, "Database Error")


@app.delete("/boarding-slots/{slot_id}")
def delete_slot(
    slot_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    try:
        slot = db.query(BoardingSlot).filter(
            BoardingSlot.id == slot_id
        ).first()

        if not slot:
            raise HTTPException(404, "Boarding slot not found")

        db.delete(slot)
        db.commit()

        return response(
            200,
            "Xóa khoang lưu trú thành công",
            None,
            None,
            request.url.path
        )

    except HTTPException:
        db.rollback()
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(500, "Database Error")