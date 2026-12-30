FROM docker.io/library/debian:13

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-pip python3-venv openssh-client git gh \
    build-essential ca-certificates curl pkg-config libnss-wrapper libstdc++6 \
    wget zip unzip inetutils-ftp lftp iputils-ping traceroute dnsutils nano \
    ffmpeg v4l-utils python3-serial \
    && rm -rf /var/lib/apt/lists/* /var/cache/apt/archives/*

RUN apt-get update && apt-get install -y --no-install-recommends \
    usbutils picocom minicom \
    && rm -rf /var/lib/apt/lists/* /var/cache/apt/archives/*

RUN curl -fsSL https://opencode.ai/v2/install -o /tmp/install-opencode.sh \
    && bash /tmp/install-opencode.sh --no-modify-path \
    && mv /root/.opencode/bin/opencode /root/.opencode/bin/opencode2 /usr/local/bin/ \
    && rm -f /tmp/install-opencode.sh

COPY pybadge/README.md /opt/pybadge/README.md
COPY pybadge/example/ /opt/pybadge/example/
COPY pybadge/pybadge-photo /usr/local/bin/pybadge-photo
COPY entrypoint.sh /usr/local/bin/opencode-entrypoint
RUN ln -s "$(dpkg -L libnss-wrapper | grep "/libnss_wrapper.so$")" /usr/local/lib/libnss_wrapper.so \
    && mkdir -m 1777 /home/opencode

ENV HOME=/home/opencode \
    SHELL=/bin/bash \
    PIP_REQUIRE_VIRTUALENV=true \
    NSS_WRAPPER_PASSWD=/tmp/opencode-nss/passwd \
    NSS_WRAPPER_GROUP=/tmp/opencode-nss/group \
    LD_PRELOAD=/usr/local/lib/libnss_wrapper.so
WORKDIR /projects
USER 1000:1000
ENTRYPOINT ["/usr/local/bin/opencode-entrypoint"]
CMD ["sleep", "infinity"]
