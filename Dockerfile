FROM python:3.12-slim-trixie
# FROM selenium/standalone-chrome:latest


RUN apt update -y

RUN apt install -y wget unzip

ARG DEBIAN_FRONTEND=noninteractive

RUN apt-get install -y tzdata

ARG DEBIAN_FRONTEND=interactive

RUN apt-get update && \
    apt-get install -y wget unzip && \
    wget -q https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb && \
    dpkg -i google-chrome-stable_current_amd64.deb || apt-get -f install -y

COPY scripts/ scripts
RUN chmod +x scripts/install_chromedriver_linux.sh
RUN scripts/install_chromedriver_linux.sh

RUN echo "" > /dev/null


COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
# Install system dependencies 
RUN apt-get update && apt-get install -y --no-install-recommends \
    git 

RUN apt-get install perl wget -y

# Set working directory
WORKDIR /app

# fetch TinyTeX installer and run it
RUN wget -qO- "https://yihui.org/tinytex/install-bin-unix.sh" | sh
# add TinyTeX to PATH variable
ENV PATH="$PATH:/root/.TinyTeX/bin/x86_64-linux"
# RUN tlmgr search --global --file "moderncv.sty"
RUN tlmgr install moderncv
RUN tlmgr install lastpage
RUN tlmgr install pgf
RUN tlmgr install marginnote
RUN tlmgr install luatex


# Copy project files
COPY . /app

# Set working directory
WORKDIR /app/



# Sync dependencies and install project
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen

# Create a non-root user
ARG UID=10001
RUN adduser \
    --disabled-password \
    --gecos "" \
    # --home "/nonexistent" \
    --shell "/sbin/nologin" \
    # --no-create-home \
    --uid "${UID}" \
    appuser
# RUN chown -R appuser:appuser /app
# RUN chown -R appuser:appuser /usr/local/bin
# USER appuser

EXPOSE 8000

HEALTHCHECK CMD curl --fail http://localhost:8000/_stcore/health


ENV PYTHONPATH=/app/src

ENV APPLICATION_AGENT_DOCKERIZED=1

# Run the application.
# CMD uv run --with streamlit streamlit run main.py
ENTRYPOINT ["uv", "run", "--with", "streamlit", "streamlit", "run", "main.py", "--server.port=8000"]
# , "--server.port=8000", "--server.address=0.0.0.0"]
