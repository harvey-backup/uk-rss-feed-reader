FROM apify/actor-python:3.13
COPY --chown=myuser:myuser src/ /usr/src/app/src/
RUN pip install --no-cache-dir apify feedparser
