```mermaid
classDiagram
class LibraryItem
LibraryItem : name String
class Folder
Folder : contents List<LibraryItem>
Folder : listContents
class File
File : extension String
File : size Long

LibraryItem <|-- Folder
LibraryItem <|-- File
Folder *-- LibraryItem

class JemyOSLibrary

class project_notes
project_notes --|> Folder
class research_folder
research_folder --|> Folder
class memory_saves
memory_saves --|> Folder

class report_2024
report_2024 --|> File
report_2024 : extension pdf
class diagram_export
diagram_export --|> File
diagram_export : extension png
class photo_1
photo_1 --|> File
photo_1 : extension jpg
class photo_2
photo_2 --|> File
photo_2 : extension jpg
class screenshot_1
screenshot_1 --|> File
screenshot_1 : extension png
class installer_app
installer_app --|> File
installer_app : extension apk
class image_1
image_1 --|> File
image_1 : extension png
class image_2
image_2 --|> File
image_2 : extension png
class image_3
image_3 --|> File
image_3 : extension png
class script_utils
script_utils --|> File
script_utils : extension py

research_folder *-- script_utils

JemyOSLibrary o-- project_notes
JemyOSLibrary o-- research_folder
JemyOSLibrary o-- memory_saves
JemyOSLibrary o-- report_2024
JemyOSLibrary o-- diagram_export
JemyOSLibrary o-- photo_1
JemyOSLibrary o-- photo_2
JemyOSLibrary o-- screenshot_1
JemyOSLibrary o-- installer_app
JemyOSLibrary o-- image_1
JemyOSLibrary o-- image_2
JemyOSLibrary o-- image_3
JemyOSLibrary o-- script_utils
```
