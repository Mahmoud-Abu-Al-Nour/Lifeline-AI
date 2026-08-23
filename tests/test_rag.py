import sys; sys.path.insert(0, 'backend'); from app.services.rag_service import process_chat_query; import warnings; warnings.filterwarnings('ignore');
try:
    process_chat_query('What should I do for severe bleeding?')
except Exception as e:
    print('CAUGHT:', repr(e))
    print('CAUSE:', repr(e.__cause__))
