.PHONY: all test demo clean

all:
	python -m seller_doctor.pipeline

test:
	python -m pytest -q

demo:
	@echo "Open http://localhost:8000/demo/"
	python -m http.server 8000

clean:
	rm -rf .pytest_cache __pycache__ */__pycache__
