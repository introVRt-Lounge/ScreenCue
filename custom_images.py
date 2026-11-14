"""Managed per-user custom images. Original bytes are copied, never edited."""
from pathlib import Path
import hashlib,os
from PySide6.QtGui import QImageReader


class ImageError(ValueError):
    pass


class ImageStore:
    def __init__(self, profile_folder):
        self.root=Path(profile_folder).resolve()
        self.folder=self.root/'images'

    @staticmethod
    def decode(path):
        path=Path(path)
        try:
            if path.stat().st_size>50*1024*1024:
                raise ImageError('Please choose an image smaller than 50 MB.')
            reader=QImageReader(str(path))
            kind=bytes(reader.format()).lower()
            if kind not in (b'png',b'jpeg',b'jpg',b'webp'):
                raise ImageError('Choose a valid PNG, JPEG, or WebP image.')
            size=reader.size()
            if size.width()<=0 or size.height()<=0 or size.width()*size.height()>40_000_000:
                raise ImageError('The image is invalid or too large. Choose an image under 40 megapixels.')
            reader.setAutoTransform(True)
            image=reader.read()
            if image.isNull():
                raise ImageError('This image could not be opened. Choose another PNG, JPEG, or WebP.')
            return image,kind
        except OSError as error:
            raise ImageError('This image is missing or cannot be read. Please choose it again.') from error

    def import_image(self, source):
        source=Path(source)
        image,kind=self.decode(source)
        data=source.read_bytes()
        extension={b'png':'.png',b'jpeg':'.jpg',b'jpg':'.jpg',b'webp':'.webp'}[kind]
        name=hashlib.sha256(data).hexdigest()+extension
        self.folder.mkdir(parents=True,exist_ok=True)
        destination=self.folder/name
        if not destination.exists():
            temporary=destination.with_suffix(extension+'.tmp')
            try:
                temporary.write_bytes(data);os.replace(temporary,destination)
            except OSError as error:
                raise ImageError('The image could not be copied into your ScreenCue data folder.') from error
        return 'images/'+name,image

    def load(self, relative):
        if not relative:return None
        candidate=(self.root/str(relative)).resolve()
        if Path(str(relative)).is_absolute() or not candidate.is_relative_to(self.folder.resolve()):
            raise ImageError('The saved image is unavailable. Using the built-in logo.')
        return self.decode(candidate)[0]
