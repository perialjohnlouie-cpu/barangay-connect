from abc import ABC, abstractmethod
from django.core.mail import send_mail
from django.conf import settings

# 1. ABSTRACTION: BaseNotificationService is an Abstract Base Class (ABC)
# It cannot be instantiated directly and serves as a template/contract for notifications.
class BaseNotificationService(ABC):
    def __init__(self, recipient):
        # 2. ENCAPSULATION: We protect the recipient data using a protected variable (_recipient)
        # and a private variable (__service_type) to hide internal implementation details.
        self._recipient = recipient
        self.__service_type = self.__class__.__name__

    # Encapsulated getter for recipient
    def get_recipient(self):
        return self._recipient

    # Encapsulated setter for recipient with basic validation
    def set_recipient(self, recipient):
        if recipient and isinstance(recipient, str):
            self._recipient = recipient.strip()

    # Encapsulated getter for private service type
    def get_service_type(self):
        return self.__service_type

    @abstractmethod
    def send_notification(self, subject, message):
        """
        Abstract method.
        Every inheriting subclass must implement its own polymorphic version of this method.
        """
        pass


# 3. INHERITANCE: EmailNotificationService inherits from BaseNotificationService
class EmailNotificationService(BaseNotificationService):
    def __init__(self, recipient_email):
        super().__init__(recipient_email)

    # 4. POLYMORPHISM: Overriding the send_notification method for email dispatch behavior
    def send_notification(self, subject, message):
        recipient = self.get_recipient()
        try:
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient],
                fail_silently=True
            )
            return f"Email notification sent successfully to {recipient} (Service: {self.get_service_type()})"
        except Exception as e:
            return f"Failed to send email to {recipient}: {str(e)}"


# 3. INHERITANCE: SMSNotificationService inherits from BaseNotificationService
class SMSNotificationService(BaseNotificationService):
    def __init__(self, recipient_phone):
        super().__init__(recipient_phone)

    # 4. POLYMORPHISM: Overriding the send_notification method for SMS dispatch behavior
    def send_notification(self, subject, message):
        recipient = self.get_recipient()
        # SMS sending simulation (polymorphic output)
        try:
            # Here we print to system logs to simulate SMS dispatch gateway
            log_msg = f"[SMS Dispatcher Gateway] Sending text to {recipient} | Msg: {message[:50]}..."
            print(log_msg)
            return f"SMS notification dispatched successfully to {recipient} (Service: {self.get_service_type()})"
        except Exception as e:
            return f"Failed to dispatch SMS to {recipient}: {str(e)}"


# POLYMORPHISM HELPER (Run-time Binding)
def dispatch_alert(service: BaseNotificationService, subject, message):
    """
    Demonstrates runtime Polymorphism:
    This function accepts any object that is an instance of BaseNotificationService.
    When service.send_notification(...) is called, Python executes the overridden 
    method corresponding to the specific object subclass at runtime (email or SMS).
    """
    result = service.send_notification(subject, message)
    print(f"[OOP Polymorphism Dispatcher] {result}")
    return result
