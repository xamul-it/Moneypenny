#!/usr/bin/env bash
set -euo pipefail

SERVICE_NAME="${SERVICE_NAME:-moneypenny}"
PROJECT_DIR="${PROJECT_DIR:-/home/htpc/Progetti/Moneypenny}"
SERVICE_TEMPLATE="${PROJECT_DIR}/scripts/systemd/moneypenny.service"
SYSTEMD_USER_DIR="${HOME}/.config/systemd/user"
SYSTEMD_TARGET="${SYSTEMD_USER_DIR}/${SERVICE_NAME}.service"

if [[ ! -f "${SERVICE_TEMPLATE}" ]]; then
  echo "Service template not found: ${SERVICE_TEMPLATE}" >&2
  exit 1
fi

if [[ ! -x "${PROJECT_DIR}/.venv/bin/python" ]]; then
  echo "Python venv not found or not executable: ${PROJECT_DIR}/.venv/bin/python" >&2
  exit 1
fi

echo "Installing ${SERVICE_NAME}.service to ${SYSTEMD_TARGET}"
mkdir -p "${SYSTEMD_USER_DIR}"
ln -sfn "${SERVICE_TEMPLATE}" "${SYSTEMD_TARGET}"

echo "Reloading systemd"
systemctl --user daemon-reload

echo "Enabling and starting ${SERVICE_NAME}.service"
systemctl --user enable --now "${SERVICE_NAME}.service"

echo "Service status:"
systemctl --user --no-pager --full status "${SERVICE_NAME}.service"

echo
echo "Useful commands:"
echo "  systemctl --user restart ${SERVICE_NAME}"
echo "  systemctl --user stop ${SERVICE_NAME}"
echo "  systemctl --user status ${SERVICE_NAME}"
echo "  journalctl --user -u ${SERVICE_NAME} -f"
echo
echo "Auto-start at boot without user login:"
echo "  sudo loginctl enable-linger ${USER}"
