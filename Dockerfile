ARG UV_IMAGE
ARG ISAAC_IMAGE
FROM ${UV_IMAGE} AS uv
FROM ${ISAAC_IMAGE}

USER root
ARG LOCAL_UID=1000
ARG LOCAL_GID=1000
RUN if ! getent group "${LOCAL_GID}" >/dev/null; then \
        groupadd --gid "${LOCAL_GID}" developer; \
    fi \
    && if ! getent passwd "${LOCAL_UID}" >/dev/null; then \
        useradd --uid "${LOCAL_UID}" --gid "${LOCAL_GID}" --groups 1000 \
            --home-dir /root --no-create-home --no-log-init developer; \
    fi
COPY --from=uv /uv /uvx /usr/local/bin/
COPY requirements.txt /opt/surf/requirements.txt
RUN uv pip freeze --python /opt/isaaclab-venv/bin/python --exclude-editable \
        > /opt/surf/constraints.txt \
    && uv pip install --python /opt/isaaclab-venv/bin/python \
        --constraint /opt/surf/constraints.txt -r /opt/surf/requirements.txt
COPY --chmod=755 entrypoint.sh /opt/surf/entrypoint.sh
ENV PATH="/opt/isaaclab-venv/bin:${PATH}" \
    PYTHONUNBUFFERED=1 \
    PYTHONFAULTHANDLER=1 \
    OMNICLIENT_HUB_MODE=disabled
USER isaaclab
WORKDIR /work
ENTRYPOINT ["/opt/surf/entrypoint.sh"]
CMD ["bash"]
