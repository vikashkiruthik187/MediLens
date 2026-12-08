import { useEffect, useRef, useState } from "react";
import { Camera, Upload, X } from "lucide-react";
import { Button } from "./Button";

interface CameraCaptureModalProps {
  open: boolean;
  onClose: () => void;
  onCaptureBlob: (blob: Blob, filename: string) => void;
}

export function CameraCaptureModal({
  open,
  onClose,
  onCaptureBlob,
}: CameraCaptureModalProps) {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (!open) return;
    let active = true;
    setError(null);
    setReady(false);

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setError(
        "Live camera is not supported in this browser or context (HTTPS/localhost required). Please upload a photo instead."
      );
      return;
    }

    navigator.mediaDevices
      .getUserMedia({ video: { facingMode: "environment" } })
      .then((stream) => {
        if (!active) {
          stream.getTracks().forEach((t) => t.stop());
          return;
        }
        streamRef.current = stream;
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          setReady(true);
        }
      })
      .catch((err: unknown) => {
        const name = err instanceof Error ? err.name : "";
        if (name === "NotAllowedError" || name === "PermissionDeniedError") {
          setError(
            "Camera permission was denied. Allow camera access in your browser settings, or upload a photo below."
          );
        } else {
          setError(
            "Could not access a camera on this device. You can upload a photo of the medicine box or strip below."
          );
        }
      });

    return () => {
      active = false;
      streamRef.current?.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    };
  }, [open]);

  if (!open) return null;

  const handleCapture = () => {
    const video = videoRef.current;
    if (!video) return;
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob(
      (blob) => {
        if (blob) {
          onCaptureBlob(blob, "camera-capture.jpg");
        }
      },
      "image/jpeg",
      0.92
    );
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Camera capture"
      className="fixed inset-0 z-50 flex items-center justify-center bg-ink/70 p-lg"
    >
      <div className="w-full max-w-lg rounded-xl bg-canvas p-2xl shadow-level-2 space-y-lg">
        <div className="flex items-center justify-between">
          <h2 className="font-display text-display-md font-bold text-ink">
            Scan medicine label
          </h2>
          <button
            type="button"
            aria-label="Close camera modal"
            onClick={onClose}
            className="inline-flex h-11 w-11 items-center justify-center rounded-full bg-canvas-soft text-ink hover:bg-surface-pressed"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {error ? (
          <div className="rounded-xl bg-canvas-soft p-lg text-body-sm text-ink space-y-md">
            <p>{error}</p>
            <label className="inline-flex min-h-[44px] cursor-pointer items-center gap-sm rounded-pill bg-primary px-xl py-md text-button-md text-on-primary">
              <Upload className="h-4 w-4" />
              <span>Choose photo from device</span>
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                capture="environment"
                className="sr-only"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) onCaptureBlob(f, f.name);
                }}
              />
            </label>
          </div>
        ) : (
          <div className="space-y-lg">
            <div className="overflow-hidden rounded-xl bg-ink aspect-[4/3]">
              <video
                ref={videoRef}
                autoPlay
                playsInline
                muted
                className="h-full w-full object-cover"
              />
            </div>
            <div className="flex flex-wrap items-center justify-between gap-md">
              <Button variant="subtle" onClick={onClose}>
                Cancel
              </Button>
              <Button variant="primary" disabled={!ready} onClick={handleCapture}>
                <Camera className="h-4 w-4" />
                <span>Capture & identify</span>
              </Button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
