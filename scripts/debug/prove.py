from pydantic import BaseModel
class TestModel(BaseModel):
  val: int
try:
  t = TestModel(val='abc')
except Exception as e:
  print('CAUGHT!', type(e))
