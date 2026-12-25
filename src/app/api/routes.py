from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Response, status

from app.api.dependencies import get_check_use_case, get_email_service, get_host_service, get_telegram_chat_service
from app.api.schemas import CheckSummaryRead, HealthResponse, HostCreate, HostRead, HostUpdate, MessageResponse, NotificationEmailCreate, NotificationEmailRead, NotificationEmailUpdate, TelegramChatCreate, TelegramChatRead, TelegramChatUpdate, VersionResponse
from app.api.security import require_bearer_token
from app.application.services import HostService, NotificationEmailService, TelegramChatService
from app.application.use_cases import CertificateCheckUseCase
from app.config.settings import Settings, get_settings
from app.infrastructure.db.database import check_database

router = APIRouter()
protected = [Depends(require_bearer_token)]
ResourceId = Annotated[int, Path(ge=1, le=2**63 - 1)]  # SQLite integers are 64-bit.


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    check_database()
    return HealthResponse(status="ok", database="ok")


@router.get("/version", response_model=VersionResponse)
def version(settings: Settings = Depends(get_settings)) -> VersionResponse:
    return VersionResponse(name=settings.app_name, version=settings.app_version)


@router.post("/hosts", response_model=HostRead, status_code=status.HTTP_201_CREATED, dependencies=protected)
def create_host(payload: HostCreate, service: HostService = Depends(get_host_service)):
    return service.create_host(payload.hostname, payload.port, payload.description, payload.active)


@router.get("/hosts", response_model=list[HostRead], dependencies=protected)
def list_hosts(service: HostService = Depends(get_host_service)):
    return service.list_hosts()


@router.get("/hosts/details", response_model=list[HostRead], dependencies=protected)
def list_host_details(service: HostService = Depends(get_host_service)):
    return service.list_hosts()


@router.get("/hosts/{host_id}", response_model=HostRead, dependencies=protected)
def get_host(host_id: ResourceId, service: HostService = Depends(get_host_service)):
    return service.get_host(host_id)


@router.put("/hosts/{host_id}", response_model=HostRead, dependencies=protected)
def update_host(host_id: ResourceId, payload: HostUpdate, service: HostService = Depends(get_host_service)):
    return service.update_host(host_id, payload.model_dump(exclude_unset=True))


@router.delete("/hosts/{host_id}", response_model=MessageResponse, dependencies=protected)
def delete_host(host_id: ResourceId, response: Response, service: HostService = Depends(get_host_service)):
    service.delete_host(host_id)
    response.status_code = status.HTTP_200_OK
    return MessageResponse(status="deleted")


@router.post("/notification-emails", response_model=NotificationEmailRead, status_code=status.HTTP_201_CREATED, dependencies=protected)
def create_notification_email(payload: NotificationEmailCreate, service: NotificationEmailService = Depends(get_email_service)):
    return service.create_email(str(payload.email), payload.description, payload.active)


@router.get("/notification-emails", response_model=list[NotificationEmailRead], dependencies=protected)
def list_notification_emails(service: NotificationEmailService = Depends(get_email_service)):
    return service.list_emails()


@router.get("/notification-emails/{recipient_id}", response_model=NotificationEmailRead, dependencies=protected)
def get_notification_email(recipient_id: ResourceId, service: NotificationEmailService = Depends(get_email_service)):
    return service.get_email(recipient_id)


@router.put("/notification-emails/{recipient_id}", response_model=NotificationEmailRead, dependencies=protected)
def update_notification_email(recipient_id: ResourceId, payload: NotificationEmailUpdate, service: NotificationEmailService = Depends(get_email_service)):
    return service.update_email(recipient_id, payload.model_dump(exclude_unset=True))


@router.delete("/notification-emails/{recipient_id}", response_model=MessageResponse, dependencies=protected)
def delete_notification_email(recipient_id: ResourceId, response: Response, service: NotificationEmailService = Depends(get_email_service)):
    service.delete_email(recipient_id)
    response.status_code = status.HTTP_200_OK
    return MessageResponse(status="deleted")


@router.post("/notification-telegram-chats", response_model=TelegramChatRead, status_code=status.HTTP_201_CREATED, dependencies=protected)
def create_notification_telegram_chat(payload: TelegramChatCreate, service: TelegramChatService = Depends(get_telegram_chat_service)):
    return service.create_chat(payload.chat_id, payload.description, payload.active)


@router.get("/notification-telegram-chats", response_model=list[TelegramChatRead], dependencies=protected)
def list_notification_telegram_chats(service: TelegramChatService = Depends(get_telegram_chat_service)):
    return service.list_chats()


@router.get("/notification-telegram-chats/{recipient_id}", response_model=TelegramChatRead, dependencies=protected)
def get_notification_telegram_chat(recipient_id: ResourceId, service: TelegramChatService = Depends(get_telegram_chat_service)):
    return service.get_chat(recipient_id)


@router.put("/notification-telegram-chats/{recipient_id}", response_model=TelegramChatRead, dependencies=protected)
def update_notification_telegram_chat(recipient_id: ResourceId, payload: TelegramChatUpdate, service: TelegramChatService = Depends(get_telegram_chat_service)):
    return service.update_chat(recipient_id, payload.model_dump(exclude_unset=True))


@router.delete("/notification-telegram-chats/{recipient_id}", response_model=MessageResponse, dependencies=protected)
def delete_notification_telegram_chat(recipient_id: ResourceId, response: Response, service: TelegramChatService = Depends(get_telegram_chat_service)):
    service.delete_chat(recipient_id)
    response.status_code = status.HTTP_200_OK
    return MessageResponse(status="deleted")


@router.post("/checks/run", response_model=CheckSummaryRead, dependencies=protected)
def run_all_checks(notify: bool = True, use_case: CertificateCheckUseCase = Depends(get_check_use_case)):
    return use_case.run_all_active(notify=notify)


@router.post("/checks/hosts/{host_id}/run", response_model=HostRead, dependencies=protected)
def run_host_check(host_id: ResourceId, notify: bool = True, use_case: CertificateCheckUseCase = Depends(get_check_use_case)):
    return use_case.run_host(host_id, notify=notify)
