FROM python:3.13.17-trixie
RUN apt-get update \
    && apt-get install -y --no-install-recommends --only-upgrade libunbound8 \
    && rm -rf /var/lib/apt/lists/*

# Keeps Python from generating .pyc files in the container
ENV PYTHONDONTWRITEBYTECODE=1

# Turns off buffering for easier container logging
ENV PYTHONUNBUFFERED=1

# Debian trixie useradd defaults HOME_MODE to 0700; OpenShift runs as an arbitrary
# UID that must still read the app files, so keep the bookworm-era 0755.
RUN useradd --create-home --shell /bin/bash app_user \
    && chmod 0755 /home/app_user
WORKDIR /home/app_user
COPY requirements.txt ./
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libpq-dev \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir -r requirements.txt
USER app_user
COPY . .
ENTRYPOINT ["/bin/sh", "./entrypoint.sh"]
