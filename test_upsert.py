from app.database import SessionLocal, Base, engine
from app.models import AISessionExtract
from uuid import uuid4
from app.ai_extractor import save_extraction

# ensure tables exist
Base.metadata.create_all(bind=engine)

sess = SessionLocal()

session_id = uuid4()

data={"insights":{"summary":"s","key_points":["a"],"action_items":["b"],"entities":{"people":[],"phone_numbers":[],"dates":[],"locations":[],"intent":"support"}},"model_name":"m","latency_ms":123,"token_usage":10}

save_extraction(sess, session_id, data)
print('first insert done')
# modify data and call again
 data["insights"]["summary"]="updated"
save_extraction(sess, session_id, data)
print('second upsert done')
row = sess.query(AISessionExtract).filter(AISessionExtract.session_id==session_id).first()
print('row summary =', row.summary)
sess.close()