# OrcaSlicer CLI, headless, with its plain JSON system profiles for flattening.
FROM ubuntu:24.04
ARG ORCA=2.5.3
ARG TARGETARCH
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates curl xvfb xauth libgl1 libegl1 libopengl0 libglu1-mesa libgtk-3-0t64 libwebkit2gtk-4.1-0 \
      libgstreamer1.0-0 libgstreamer-plugins-base1.0-0 libfuse2t64 locales git python3 \
    && locale-gen en_US.UTF-8 && rm -rf /var/lib/apt/lists/*
RUN set -e; \
    case "$TARGETARCH" in arm64) A=_aarch64;; *) A=;; esac; \
    curl -fsSL -o /tmp/orca.AppImage \
      "https://github.com/OrcaSlicer/OrcaSlicer/releases/download/v${ORCA}/OrcaSlicer_Linux_AppImage_Ubuntu2404${A}_V${ORCA}.AppImage"; \
    chmod +x /tmp/orca.AppImage; cd /opt && /tmp/orca.AppImage --appimage-extract >/dev/null; \
    mv /opt/squashfs-root /opt/orca; rm /tmp/orca.AppImage
RUN git clone -q --depth 1 --filter=blob:none --sparse -b v${ORCA} https://github.com/OrcaSlicer/OrcaSlicer /opt/src \
    && cd /opt/src && git sparse-checkout set resources/profiles/BBL resources/profiles/Prusa resources/profiles/Creality \
    && mv resources/profiles /opt/profiles && rm -rf /opt/src
ENV LANG=en_US.UTF-8 PATH=/opt/orca/bin:$PATH
WORKDIR /work
