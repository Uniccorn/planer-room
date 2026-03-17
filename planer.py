import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
import json
import os

class Room:
    """Класс представляющий комнату на плане"""
    def __init__(self, name, width, height, x, y, color="#ADD8E6"):
        self.name = name
        self.width = width  # в метрах
        self.height = height  # в метрах
        self.x = x  # позиция на холсте (пиксели)
        self.y = y  # позиция на холсте (пиксели)
        self.color = color
        self.rectangle_id = None
    
    def get_area(self):
        """Расчёт площади комнаты"""
        return round(self.width * self.height, 2)
    
    def to_dict(self):
        """Сериализация в словарь"""
        return {
            'name': self.name,
            'width': self.width,
            'height': self.height,
            'x': self.x,
            'y': self.y,
            'color': self.color
        }
    
    @staticmethod
    def from_dict(data):
        """Десериализация из словаря"""
        return Room(
            data['name'],
            data['width'],
            data['height'],
            data['x'],
            data['y'],
            data.get('color', '#ADD8E6')
        )


class ArchitecturalPlanner:
    """Основной класс приложения Архитектурный планировщик"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Архитектурный планировщик v1.0")
        self.root.geometry("1200x800")
        
        # Масштаб: 1 метр = 50 пикселей
        self.scale = 50  # пикселей на метр
        
        # Размеры проекта (в метрах)
        self.project_width = 20  # метров
        self.project_height = 15  # метров
        
        # Список комнат
        self.rooms = []
        
        # Для Drag-and-Drop
        self.drag_data = {"item": None, "x": 0, "y": 0}
        
        # Текущая выбранная комната
        self.selected_room = None
        
        self._create_widgets()
        self._draw_project_area()
        self._update_info_panel()
    
    def _create_widgets(self):
        """Создание элементов интерфейса"""
        
        # Верхняя панель инструментов
        toolbar = ttk.Frame(self.root)
        toolbar.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)
        
        ttk.Button(toolbar, text="Новый проект", command=self.new_project).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="Добавить комнату", command=self.add_room).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="Удалить комнату", command=self.delete_room).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="Изменить размеры", command=self.edit_room).pack(side=tk.LEFT, padx=2)
        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=5)
        ttk.Button(toolbar, text="Сохранить проект", command=self.save_project).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="Загрузить проект", command=self.load_project).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="Экспорт PNG", command=self.export_png).pack(side=tk.LEFT, padx=2)
        
        # Основная область
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Левая панель - холст с планом
        canvas_frame = ttk.LabelFrame(main_frame, text="План помещения")
        canvas_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.canvas = tk.Canvas(canvas_frame, bg="white", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        # Привязка событий для Drag-and-Drop
        self.canvas.bind("<ButtonPress-1>", self._on_drag_start)
        self.canvas.bind("<B1-Motion>", self._on_drag_motion)
        self.canvas.bind("<ButtonRelease-1>", self._on_drag_drop)
        self.canvas.bind("<Button-1>", self._on_canvas_click)
        
        # Правая панель - информация
        info_frame = ttk.LabelFrame(main_frame, text="Информация о проекте")
        info_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(5, 0))
        
        self.info_text = tk.Text(info_frame, width=30, height=20, state=tk.DISABLED)
        self.info_text.pack(fill=tk.BOTH, expand=True)
        
        # Нижняя панель статуса
        status_frame = ttk.Frame(self.root)
        status_frame.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.status_label = ttk.Label(status_frame, text="Готов к работе", relief=tk.SUNKEN)
        self.status_label.pack(fill=tk.X, padx=5, pady=2)
        
        # Масштаб
        scale_frame = ttk.LabelFrame(self.root, text="Масштаб")
        scale_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=5)
        
        self.scale_var = tk.IntVar(value=50)
        scale_slider = ttk.Scale(scale_frame, from_=20, to=100, variable=self.scale_var, 
                                orient=tk.HORIZONTAL, command=self._change_scale)
        scale_slider.pack(fill=tk.X, padx=10, pady=5)
        
        self.scale_label = ttk.Label(scale_frame, text="1 м = 50 пикселей")
        self.scale_label.pack()
    
    def _draw_project_area(self):
        """Отрисовка области проекта"""
        self.canvas.delete("all")
        
        # Рисуем границы проекта
        project_width_px = self.project_width * self.scale
        project_height_px = self.project_height * self.scale
        
        # Фон проекта
        self.canvas.create_rectangle(0, 0, project_width_px, project_height_px, 
                                    fill="#F0F0F0", outline="#333333", width=2)
        
        # Сетка (каждый метр)
        for i in range(0, self.project_width + 1):
            x = i * self.scale
            self.canvas.create_line(x, 0, x, project_height_px, fill="#CCCCCC", dash=(2, 2))
            self.canvas.create_text(x + 5, 10, text=f"{i}м", fill="#666666", anchor=tk.NW)
        
        for i in range(0, self.project_height + 1):
            y = i * self.scale
            self.canvas.create_line(0, y, project_width_px, y, fill="#CCCCCC", dash=(2, 2))
            self.canvas.create_text(5, y + 5, text=f"{i}м", fill="#666666", anchor=tk.NW)
        
        # Рисуем все комнаты
        for room in self.rooms:
            self._draw_room(room)
        
        self._update_info_panel()
    
    def _draw_room(self, room):
        """Отрисовка одной комнаты"""
        width_px = room.width * self.scale
        height_px = room.height * self.scale
        
        # Прямоугольник комнаты
        room.rectangle_id = self.canvas.create_rectangle(
            room.x, room.y,
            room.x + width_px, room.y + height_px,
            fill=room.color,
            outline="#000000",
            width=2,
            tags=f"room_{room.name}"
        )
        
        # Название комнаты
        self.canvas.create_text(
            room.x + width_px / 2,
            room.y + height_px / 2,
            text=f"{room.name}\n{room.width}x{room.height}м\n{room.get_area()}м²",
            font=("Arial", 10, "bold"),
            fill="#000000",
            tags=f"room_{room.name}"
        )
    
    def _on_drag_start(self, event):
        """Начало перетаскивания"""
        # Находим объект под курсором
        item = self.canvas.find_closest(event.x, event.y)
        
        # Проверяем, это ли комната
        for room in self.rooms:
            if room.rectangle_id in item:
                self.drag_data["item"] = room
                self.drag_data["x"] = event.x
                self.drag_data["y"] = event.y
                self.selected_room = room
                self._highlight_room(room)
                self.status_label.config(text=f"Перемещение: {room.name}")
                break
    
    def _on_drag_motion(self, event):
        """Процесс перетаскивания"""
        if self.drag_data["item"]:
            room = self.drag_data["item"]
            dx = event.x - self.drag_data["x"]
            dy = event.y - self.drag_data["y"]
            
            # Новая позиция
            new_x = room.x + dx
            new_y = room.y + dy
            
            # Проверка границ проекта
            max_x = (self.project_width - room.width) * self.scale
            max_y = (self.project_height - room.height) * self.scale
            
            new_x = max(0, min(new_x, max_x))
            new_y = max(0, min(new_y, max_y))
            
            # Перемещаем комнату
            self.canvas.move(room.rectangle_id, dx, dy)
            # Перемещаем текст (следующий элемент после rectangle)
            self.canvas.move(self.canvas.find_withtag(f"room_{room.name}")[1], dx, dy)
            
            room.x = new_x
            room.y = new_y
            
            self.drag_data["x"] = event.x
            self.drag_data["y"] = event.y
    
    def _on_drag_drop(self, event):
        """Завершение перетаскивания"""
        if self.drag_data["item"]:
            self.status_label.config(text="Готов к работе")
            self.drag_data["item"] = None
            self._check_overlaps()
    
    def _on_canvas_click(self, event):
        """Клик по холсту (выбор комнаты)"""
        item = self.canvas.find_closest(event.x, event.y)
        
        # Сброс выделения
        for room in self.rooms:
            self.canvas.itemconfig(room.rectangle_id, outline="#000000", width=2)
        
        # Поиск выбранной комнаты
        self.selected_room = None
        for room in self.rooms:
            if room.rectangle_id in item:
                self.selected_room = room
                self._highlight_room(room)
                break
        
        self._update_info_panel()
    
    def _highlight_room(self, room):
        """Подсветка выбранной комнаты"""
        self.canvas.itemconfig(room.rectangle_id, outline="#FF0000", width=3)
    
    def _check_overlaps(self):
        """Проверка наложения комнат"""
        for i, room1 in enumerate(self.rooms):
            for j, room2 in enumerate(self.rooms):
                if i < j:
                    # Проверка пересечения прямоугольников
                    if (room1.x < room2.x + room2.width * self.scale and
                        room1.x + room1.width * self.scale > room2.x and
                        room1.y < room2.y + room2.height * self.scale and
                        room1.y + room1.height * self.scale > room2.y):
                        messagebox.showwarning("Внимание", 
                            f"Комнаты '{room1.name}' и '{room2.name}' пересекаются!")
                        return
    
    def _change_scale(self, value):
        """Изменение масштаба"""
        self.scale = int(float(value))
        self.scale_label.config(text=f"1 м = {self.scale} пикселей")
        self._draw_project_area()
    
    def _update_info_panel(self):
        """Обновление информационной панели"""
        self.info_text.config(state=tk.NORMAL)
        self.info_text.delete(1.0, tk.END)
        
        total_area = sum(room.get_area() for room in self.rooms)
        
        info = f"=== ИНФОРМАЦИЯ О ПРОЕКТЕ ===\n\n"
        info += f"Размеры проекта: {self.project_width}м x {self.project_height}м\n"
        info += f"Общая площадь: {self.project_width * self.project_height}м²\n\n"
        info += f"=== КОМНАТЫ ({len(self.rooms)}) ===\n\n"
        
        for room in self.rooms:
            info += f"📍 {room.name}\n"
            info += f"   Размеры: {room.width}м x {room.height}м\n"
            info += f"   Площадь: {room.get_area()}м²\n"
            info += f"   Позиция: ({room.x//self.scale}м, {room.y//self.scale}м)\n\n"
        
        info += f"=== ИТОГО ===\n"
        info += f"Застроенная площадь: {total_area}м²\n"
        info += f"Свободная площадь: {self.project_width * self.project_height - total_area}м²\n"
        info += f"Процент застройки: {(total_area / (self.project_width * self.project_height)) * 100:.1f}%"
        
        self.info_text.insert(tk.END, info)
        self.info_text.config(state=tk.DISABLED)
    
    def new_project(self):
        """Создание нового проекта"""
        if self.rooms:
            if not messagebox.askyesno("Подтверждение", 
                "Текущий проект не сохранён. Создать новый?"):
                return
        
        # Запрос размеров проекта
        width = simpledialog.askinteger("Размеры проекта", 
            "Ширина проекта (метры):", minvalue=5, maxvalue=50, initialvalue=20)
        height = simpledialog.askinteger("Размеры проекта", 
            "Высота проекта (метры):", minvalue=5, maxvalue=50, initialvalue=15)
        
        if width and height:
            self.project_width = width
            self.project_height = height
            self.rooms = []
            self._draw_project_area()
            self.status_label.config(text="Новый проект создан")
    
    def add_room(self):
        """Добавление новой комнаты"""
        # Диалог создания комнаты
        dialog = tk.Toplevel(self.root)
        dialog.title("Добавить комнату")
        dialog.geometry("300x250")
        dialog.transient(self.root)
        dialog.grab_set()
        
        ttk.Label(dialog, text="Название комнаты:").pack(pady=5)
        name_entry = ttk.Entry(dialog, width=30)
        name_entry.pack(pady=5)
        name_entry.insert(0, f"Комната {len(self.rooms) + 1}")
        
        ttk.Label(dialog, text="Ширина (метры):").pack(pady=5)
        width_entry = ttk.Entry(dialog, width=30)
        width_entry.pack(pady=5)
        width_entry.insert(0, "4")
        
        ttk.Label(dialog, text="Высота (метры):").pack(pady=5)
        height_entry = ttk.Entry(dialog, width=30)
        height_entry.pack(pady=5)
        height_entry.insert(0, "3")
        
        ttk.Label(dialog, text="Цвет:").pack(pady=5)
        color_var = tk.StringVar(value="#ADD8E6")
        color_entry = ttk.Entry(dialog, textvariable=color_var, width=30)
        color_entry.pack(pady=5)
        
        def create():
            try:
                name = name_entry.get().strip()
                width = float(width_entry.get())
                height = float(height_entry.get())
                color = color_var.get()
                
                if not name:
                    raise ValueError("Введите название комнаты")
                if width <= 0 or height <= 0:
                    raise ValueError("Размеры должны быть положительными")
                if width > self.project_width or height > self.project_height:
                    raise ValueError("Размеры комнаты превышают размеры проекта")
                
                # Создаём комнату в центре проекта
                x = (self.project_width * self.scale) / 2 - (width * self.scale) / 2
                y = (self.project_height * self.scale) / 2 - (height * self.scale) / 2
                
                room = Room(name, width, height, x, y, color)
                self.rooms.append(room)
                
                self._draw_project_area()
                self.status_label.config(text=f"Добавлена комната: {name}")
                dialog.destroy()
                
            except ValueError as e:
                messagebox.showerror("Ошибка", str(e))
        
        ttk.Button(dialog, text="Создать", command=create).pack(pady=10)
    
    def delete_room(self):
        """Удаление выбранной комнаты"""
        if not self.selected_room:
            messagebox.showwarning("Внимание", "Выберите комнату для удаления")
            return
        
        if messagebox.askyesno("Подтверждение", 
            f"Удалить комнату '{self.selected_room.name}'?"):
            self.rooms.remove(self.selected_room)
            self.selected_room = None
            self._draw_project_area()
            self.status_label.config(text="Комната удалена")
    
    def edit_room(self):
        """Редактирование выбранной комнаты"""
        if not self.selected_room:
            messagebox.showwarning("Внимание", "Выберите комнату для редактирования")
            return
        
        dialog = tk.Toplevel(self.root)
        dialog.title("Редактировать комнату")
        dialog.geometry("300x200")
        dialog.transient(self.root)
        dialog.grab_set()
        
        room = self.selected_room
        
        ttk.Label(dialog, text="Название:").pack(pady=5)
        name_entry = ttk.Entry(dialog, width=30)
        name_entry.pack(pady=5)
        name_entry.insert(0, room.name)
        
        ttk.Label(dialog, text="Ширина (метры):").pack(pady=5)
        width_entry = ttk.Entry(dialog, width=30)
        width_entry.pack(pady=5)
        width_entry.insert(0, str(room.width))
        
        ttk.Label(dialog, text="Высота (метры):").pack(pady=5)
        height_entry = ttk.Entry(dialog, width=30)
        height_entry.pack(pady=5)
        height_entry.insert(0, str(room.height))
        
        def save():
            try:
                room.name = name_entry.get().strip()
                room.width = float(width_entry.get())
                room.height = float(height_entry.get())
                
                if room.width <= 0 or room.height <= 0:
                    raise ValueError("Размеры должны быть положительными")
                
                self._draw_project_area()
                self.status_label.config(text=f"Комната '{room.name}' обновлена")
                dialog.destroy()
                
            except ValueError as e:
                messagebox.showerror("Ошибка", str(e))
        
        ttk.Button(dialog, text="Сохранить", command=save).pack(pady=10)
    
    def save_project(self):
        """Сохранение проекта в файл"""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON файлы", "*.json"), ("Все файлы", "*.*")],
            title="Сохранить проект"
        )
        
        if file_path:
            try:
                data = {
                    'project_width': self.project_width,
                    'project_height': self.project_height,
                    'scale': self.scale,
                    'rooms': [room.to_dict() for room in self.rooms]
                }
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                
                self.status_label.config(text=f"Проект сохранён: {os.path.basename(file_path)}")
                messagebox.showinfo("Успех", "Проект успешно сохранён!")
                
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось сохранить проект: {e}")
    
    def load_project(self):
        """Загрузка проекта из файла"""
        if self.rooms:
            if not messagebox.askyesno("Подтверждение", 
                "Текущий проект не сохранён. Загрузить другой?"):
                return
        
        file_path = filedialog.askopenfilename(
            filetypes=[("JSON файлы", "*.json"), ("Все файлы", "*.*")],
            title="Загрузить проект"
        )
        
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                self.project_width = data['project_width']
                self.project_height = data['project_height']
                self.scale = data.get('scale', 50)
                self.rooms = [Room.from_dict(r) for r in data['rooms']]
                
                self.scale_var.set(self.scale)
                self.scale_label.config(text=f"1 м = {self.scale} пикселей")
                self._draw_project_area()
                
                self.status_label.config(text=f"Проект загружен: {os.path.basename(file_path)}")
                
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось загрузить проект: {e}")
    
    def export_png(self):
        """Экспорт плана как изображения"""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG файлы", "*.png"), ("Все файлы", "*.*")],
            title="Экспорт изображения"
        )
        
        if file_path:
            try:
                # Сохраняем холст как postscript и конвертируем
                ps_file = file_path.replace('.png', '.ps')
                self.canvas.postscript(file=ps_file, colormode='color')
                
                # Для PNG требуется PIL, если нет - оставляем PS
                try:
                    from PIL import Image
                    img = Image.open(ps_file)
                    img.save(file_path)
                    os.remove(ps_file)
                except ImportError:
                    # PIL не установлен, оставляем PS файл
                    os.rename(ps_file, file_path.replace('.png', '.ps'))
                    file_path = file_path.replace('.png', '.ps')
                
                self.status_label.config(text=f"Экспорт выполнен: {os.path.basename(file_path)}")
                messagebox.showinfo("Успех", f"План экспортирован!\n{file_path}")
                
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось экспортировать: {e}")


def main():
    """Точка входа в приложение"""
    root = tk.Tk()
    
    # Установка иконки (если есть)
    try:
        root.iconbitmap('icon.ico')
    except:
        pass
    
    app = ArchitecturalPlanner(root)
    root.mainloop()


if __name__ == "__main__":
    main()