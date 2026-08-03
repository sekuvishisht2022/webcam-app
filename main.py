import cv2
import time
import os
from emailing import send_email
from threading import Thread


IMAGES_FOLDER = "images"
os.makedirs(IMAGES_FOLDER, exist_ok=True)

video = cv2.VideoCapture(0)

if not video.isOpened():
    raise RuntimeError("Could not open the camera.")

time.sleep(1)

first_frame = None
status_list = [0, 0]
count = 1
image_with_object = None
email_threads = []


def send_email_and_clean(image_path):
    try:
        print(f"Sending email with {image_path}")

        send_email(image_path)

        print("Email sent successfully.")

        if os.path.exists(image_path):
            os.remove(image_path)

    except Exception as error:
        print(f"Email could not be sent: {error}")


try:
    while True:
        status = 0

        check, frame = video.read()

        if not check or frame is None:
            print("Could not read a frame from the camera.")
            break

        gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray_frame_blurred = cv2.GaussianBlur(
            gray_frame,
            (21, 21),
            0
        )

        if first_frame is None:
            first_frame = gray_frame_blurred
            continue

        delta_frame = cv2.absdiff(
            first_frame,
            gray_frame_blurred
        )

        thresh_frame = cv2.threshold(
            delta_frame,
            60,
            255,
            cv2.THRESH_BINARY
        )[1]

        dilated_frame = cv2.dilate(
            thresh_frame,
            None,
            iterations=2
        )

        contours, _ = cv2.findContours(
            dilated_frame,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )

        for contour in contours:
            if cv2.contourArea(contour) < 5000:
                continue

            status = 1

            x, y, width, height = cv2.boundingRect(contour)

            cv2.rectangle(
                frame,
                (x, y),
                (x + width, y + height),
                (0, 255, 0),
                3
            )

            image_path = os.path.join(
                IMAGES_FOLDER,
                f"{count}.png"
            )

            if cv2.imwrite(image_path, frame):
                image_with_object = image_path
                count += 1
            else:
                print(f"Could not save {image_path}")

        status_list.append(status)
        status_list = status_list[-2:]

        # Send after motion changes from present to absent.
        if (
            status_list[0] == 1
            and status_list[1] == 0
            and image_with_object is not None
        ):
            image_to_send = image_with_object
            image_with_object = None

            email_thread = Thread(
                target=send_email_and_clean,
                args=(image_to_send,)
            )

            email_thread.start()
            email_threads.append(email_thread)

        print(status_list)

        cv2.imshow("Motion Detection", dilated_frame)
        cv2.imshow("Video", frame)

        key = cv2.waitKey(1) & 0xFF

        if key == ord("q"):
            if image_with_object is not None:
                image_to_send = image_with_object
                image_with_object = None

                email_thread = Thread(
                    target=send_email_and_clean,
                    args=(image_to_send,)
                )

                email_thread.start()
                email_threads.append(email_thread)

            break

finally:
    video.release()
    cv2.destroyAllWindows()

    # Wait for active email threads to finish before Python exits.
    for email_thread in email_threads:
        email_thread.join()