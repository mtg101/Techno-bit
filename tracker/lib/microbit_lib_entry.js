// What the tracker page needs from the micro:bit Educational Foundation's libraries (MIT licence):
// pair with a micro:bit and send it a hex over WebUSB, and put files into MicroPython's hex.
export { createUSBConnection } from "@microbit/microbit-connection/usb";
export { MicropythonFsHex, microbitBoardId } from "@microbit/microbit-fs";
