.PHONY: build check deploy all
build:
	python3 build.py
check: build
	python3 scripts/check.py
	python3 scripts/seo_audit.py
deploy: check
	python3 scripts/deploy_vercel.py
all: deploy
	@echo "Live: https://whyvisa-com.vercel.app/"
