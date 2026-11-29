create:
	@source .venv/bin/activate

run:
	@uvicorn app.main:app --reload
