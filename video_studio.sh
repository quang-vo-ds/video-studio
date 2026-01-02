#!/bin/bash

source .env

case "$1" in
    -d|--down)
        if [ "$2" = "-v" ] || [ "$2" = "--volumes" ]; then
            docker compose --profile dev down --volumes
        else
            docker compose --profile dev down
        fi
        ;;
    -h|--help)
        echo "Usage: $0 [OPTIONS]"
        echo ""
        echo "Options:"
        echo "  -d, --down             Stop and remove containers"
        echo "  -d -v, --down --volumes  Stop containers and remove volumes"
        echo "  -h, --help             Show this help message"
        echo ""
        echo "Without options, starts the application (builds and runs containers)"
        ;;
    *)
        if [ "$APP_ENV" = "dev" ]; then
            docker compose --profile dev up --build
        else
            docker compose up --build
        fi
        ;;
esac
