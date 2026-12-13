from ninja import Schema


class ErrorOut(Schema):
    detail: str


class MessageOut(Schema):
    message: str
