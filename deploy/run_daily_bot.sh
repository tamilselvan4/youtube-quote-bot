#!/bin/bash
MODE="${1:-auto}"
export PATH="/home/ubuntu/quote-env/bin:$PATH"
cd /home/ubuntu/youtube-quote-bot
set -a
[ -f .env ] && . ./.env
set +a
echo "=== Starting Daily Run [$MODE] at $(date) ===" >> /home/ubuntu/bot_cron.log
/home/ubuntu/quote-env/bin/python3 -u generate_video.py --mode "$MODE" >> /home/ubuntu/bot_cron.log 2>&1
EXIT_CODE=$?
echo "=== Finished Daily Run [$MODE] at $(date) with exit code $EXIT_CODE ===" >> /home/ubuntu/bot_cron.log
exit $EXIT_CODE
