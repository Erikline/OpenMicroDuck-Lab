#!/bin/sh
# One retry covers transient contention while the web server builds the scene.
url=http://127.0.0.1:18760/
for attempt in 1 2; do
    if curl --noproxy '*' --max-time 5 --silent --fail "$url" --output /dev/null; then
        exit 0
    fi
    sleep 3
done
exec systemctl --user restart openmd-gallery.service
