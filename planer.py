# @title Архитектурный планировщик для Colab
# Установка необходимых библиотек
!pip install ipywidgets matplotlib numpy Pillow
!jupyter nbextension enable --py widgetsnbextension

import ipywidgets as widgets
from IPython.display import display, clear_output, HTML
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.backends.backend_agg import FigureCanvasAgg
import numpy as np
import io
from PIL import Image
import json
from datetime import datetime

# Стили для интерфейса
css = """
<style>
    .widget-label { font-weight: bold; color: #2c3e50; }
    .widget-button { background-color: #3498db; color: white; border: none; padding: 8px 16px; border-radius: 4px; }
    .widget-button:hover { background-color: #2980b9; }
    .success-button { background-color: #27ae60; }
    .success-button:hover { background-color: #229954; }
    .danger-button { background-color: #e74c3c; }
    .danger-button:hover { background-color: #c0392b; }
    .info-box { background-color: #ecf0f1; padding: 10px; border-radius: 5px; margin: 10px 0; }
    .title { color: #2c3e50; text-align: center; }
    .stat-card { background: white; border-radius: 8px; padding: 15px; margin: 10px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
</style>
"""

display(HTML(css))

class Room:
    """Класс для представления комнаты"""
    def __init__(self, name, width, height, x=0, y=0, color=None, room_id=None):
        self.name = name
        self.width = width
        self.height = height
        self.x = x
        self.y = y
        self.id = room_id or id(self)
        self.windows = []  # позиции окон относительно комнаты
        self.doors = []    # позиции дверей
        self.color = color or self._generate_color(name)
        
    def _generate_color(self, name):
        """Генерация цвета на основе имени"""
        colors = {
            'гостиная': '#FFB6C1', 'спальня': '#87CEEB', 'кухня': '#98FB98',
            'ванная': '#ADD8E6', 'туалет': '#E6E6FA', 'прихожая': '#F0E68C',
            'детская': '#FFD700', 'кабинет': '#DDA0DD', 'гардероб': '#CD853F',
            'кладовая': '#DEB887', 'балкон': '#F5DEB3', 'коридор': '#D3D3D3'
        }
        for key, color in colors.items():
            if key in name.lower():
                return color
        # Случайный пастельный цвет
        return f'#{np.random.randint(0x90, 0xFF):02x}{np.random.randint(0x90, 0xFF):02x}{np.random.randint(0x90, 0xFF):02x}'
    
    def area(self):
        return self.width * self.height
    
    def add_window(self, x=0.5, y=0.5, width=0.8, height=0.5):
        """Добавление окна (координаты относительные)"""
        self.windows.append({
            'x': x, 'y': y, 
            'width': width, 
            'height': height
        })
    
    def add_door(self, x=0.8, y=0, width=0.6, height=0.2, direction='in'):
        """Добавление двери"""
        self.doors.append({
            'x': x, 'y': y,
            'width': width,
            'height': height,
            'direction': direction
        })
    
    def to_dict(self):
        """Сериализация для сохранения"""
        return {
            'name': self.name,
            'width': self.width,
            'height': self.height,
            'x': self.x,
            'y': self.y,
            'color': self.color,
            'windows': self.windows,
            'doors': self.doors
        }
    
    @classmethod
    def from_dict(cls, data):
        """Загрузка из словаря"""
        room = cls(data['name'], data['width'], data['height'], data['x'], data['y'], data['color'])
        room.windows = data.get('windows', [])
        room.doors = data.get('doors', [])
        return room

class ArchitecturalPlanner:
    def __init__(self):
        self.rooms = []
        self.house_width = 12
        self.house_height = 10
        self.selected_room = None
        self.drag_data = {'active': False, 'room': None, 'start_x': 0, 'start_y': 0}
        self.history = []  # для undo/redo
        self.history_index = -1
        
        # Настройки отображения
        self.show_grid = True
        self.show_dimensions = True
        self.snap_to_grid = True
        self.grid_size = 0.5  # метры
        
        self.setup_ui()
        self.update_display()
    
    def setup_ui(self):
        """Создание пользовательского интерфейса"""
        # Заголовок
        title = widgets.HTML("""
            <h1 style='color: #2c3e50; text-align: center;'>
                🏠 Архитектурный планировщик v2.0
            </h1>
        """)
        
        # Основные вкладки
        self.tab = widgets.Tab()
        
        # Создание вкладок
        self.tab.children = [
            self.create_project_tab(),
            self.create_rooms_tab(),
            self.create_properties_tab(),
            self.create_export_tab()
        ]
        
        self.tab.set_title(0, '📐 Проект')
        self.tab.set_title(1, '🚪 Комнаты')
        self.tab.set_title(2, '⚙️ Свойства')
        self.tab.set_title(3, '💾 Экспорт')
        
        # Область для отображения плана
        self.output = widgets.Output(layout=widgets.Layout(
            width='100%', 
            height='500px',
            border='2px solid #3498db',
            border_radius='5px'
        ))
        
        # Панель инструментов
        toolbar = self.create_toolbar()
        
        # Сборка интерфейса
        self.ui = widgets.VBox([
            title,
            toolbar,
            widgets.HBox([
                widgets.VBox([self.tab], layout=widgets.Layout(width='30%')),
                widgets.VBox([self.output], layout=widgets.Layout(width='70%'))
            ])
        ])
        
        # Статистика
        self.stats = widgets.HTML()
        self.update_stats()
    
    def create_toolbar(self):
        """Создание панели инструментов"""
        items = [
            widgets.Button(description='🔄 Обновить', button_style='info', 
                          layout=widgets.Layout(width='100px')),
            widgets.Button(description='↩️ Undo', button_style='', 
                          layout=widgets.Layout(width='80px')),
            widgets.Button(description='↪️ Redo', button_style='', 
                          layout=widgets.Layout(width='80px')),
            widgets.Button(description='🗑️ Очистить', button_style='danger', 
                          layout=widgets.Layout(width='100px')),
            widgets.ToggleButton(value=True, description='🔲 Сетка', 
                               layout=widgets.Layout(width='80px')),
            widgets.ToggleButton(value=True, description='📐 Привязка', 
                               layout=widgets.Layout(width='90px'))
        ]
        
        items[0].on_click(lambda x: self.update_display())
        items[1].on_click(lambda x: self.undo())
        items[2].on_click(lambda x: self.redo())
        items[3].on_click(lambda x: self.clear_project())
        items[4].observe(lambda x: self.toggle_grid(x['new']), 'value')
        items[5].observe(lambda x: self.toggle_snap(x['new']), 'value')
        
        return widgets.HBox(items, layout=widgets.Layout(
            justify_content='center',
            padding='10px',
            background='#ecf0f1',
            border_radius='5px',
            margin='10px 0'
        ))
    
    def create_project_tab(self):
        """Вкладка создания проекта"""
        # Размеры проекта
        self.width_slider = widgets.FloatSlider(
            value=12, min=5, max=30, step=0.5,
            description='Ширина (м):',
            style={'description_width': 'initial'},
            layout=widgets.Layout(width='95%')
        )
        
        self.height_slider = widgets.FloatSlider(
            value=10, min=5, max=30, step=0.5,
            description='Длина (м):',
            style={'description_width': 'initial'},
            layout=widgets.Layout(width='95%')
        )
        
        # Кнопка создания
        create_btn = widgets.Button(
            description='🏗️ Создать новый проект',
            button_style='primary',
            layout=widgets.Layout(width='100%')
        )
        create_btn.on_click(self.create_project)
        
        # Пресеты
        presets = widgets.Dropdown(
            options=[
                ('Выберите типовой проект...', None),
                ('Студия 30 м²', {'w': 6, 'h': 5}),
                ('1-комнатная 40 м²', {'w': 8, 'h': 5}),
                ('2-комнатная 60 м²', {'w': 10, 'h': 6}),
                ('3-комнатная 80 м²', {'w': 12, 'h': 7}),
                ('Дом 100 м²', {'w': 12, 'h': 8}),
                ('Дом 150 м²', {'w': 15, 'h': 10})
            ],
            description='Пресет:',
            layout=widgets.Layout(width='100%')
        )
        presets.observe(lambda change: self.load_preset(change['new']), 'value')
        
        return widgets.VBox([
            widgets.HTML("<h3>Создание проекта</h3>"),
            self.width_slider,
            self.height_slider,
            create_btn,
            widgets.HTML("<hr>"),
            widgets.HTML("<h4>Типовые проекты</h4>"),
            presets
        ], layout=widgets.Layout(padding='10px'))
    
    def create_rooms_tab(self):
        """Вкладка добавления комнат"""
        self.room_name = widgets.Text(
            value='Гостиная',
            description='Название:',
            style={'description_width': 'initial'},
            layout=widgets.Layout(width='100%')
        )
        
        self.room_width = widgets.BoundedFloatText(
            value=5, min=1, max=10, step=0.5,
            description='Ширина (м):',
            style={'description_width': 'initial'},
            layout=widgets.Layout(width='100%')
        )
        
        self.room_height = widgets.BoundedFloatText(
            value=4, min=1, max=10, step=0.5,
            description='Длина (м):',
            style={'description_width': 'initial'},
            layout=widgets.Layout(width='100%')
        )
        
        # Кнопка добавления
        add_btn = widgets.Button(
            description='➕ Добавить комнату',
            button_style='success',
            layout=widgets.Layout(width='100%')
        )
        add_btn.on_click(self.add_room)
        
        # Список комнат
        self.room_list = widgets.Select(
            options=[],
            description='Комнаты:',
            layout=widgets.Layout(width='100%', height='150px')
        )
        self.room_list.observe(self.select_room, 'value')
        
        # Кнопки управления
        btn_row = widgets.HBox([
            widgets.Button(description='✏️ Переименовать', layout=widgets.Layout(width='50%')),
            widgets.Button(description='🗑️ Удалить', button_style='danger', 
                         layout=widgets.Layout(width='50%'))
        ])
        btn_row.children[0].on_click(self.rename_room)
        btn_row.children[1].on_click(self.delete_room)
        
        return widgets.VBox([
            widgets.HTML("<h3>Добавление комнаты</h3>"),
            self.room_name,
            widgets.HBox([self.room_width, self.room_height]),
            add_btn,
            widgets.HTML("<hr>"),
            widgets.HTML("<h4>Существующие комнаты</h4>"),
            self.room_list,
            btn_row
        ], layout=widgets.Layout(padding='10px'))
    
    def create_properties_tab(self):
        """Вкладка свойств комнаты"""
        self.room_info = widgets.HTML(
            "<div class='info-box'>Выберите комнату на плане или в списке</div>"
        )
        
        # Позиция
        self.pos_x = widgets.FloatSlider(
            value=0, min=0, max=10, step=0.5,
            description='X:',
            disabled=True,
            layout=widgets.Layout(width='100%')
        )
        self.pos_x.observe(self.update_position, 'value')
        
        self.pos_y = widgets.FloatSlider(
            value=0, min=0, max=10, step=0.5,
            description='Y:',
            disabled=True,
            layout=widgets.Layout(width='100%')
        )
        self.pos_y.observe(self.update_position, 'value')
        
        # Размеры
        self.prop_width = widgets.FloatSlider(
            value=5, min=1, max=10, step=0.5,
            description='Ширина:',
            disabled=True,
            layout=widgets.Layout(width='100%')
        )
        self.prop_width.observe(self.update_size, 'value')
        
        self.prop_height = widgets.FloatSlider(
            value=4, min=1, max=10, step=0.5,
            description='Длина:',
            disabled=True,
            layout=widgets.Layout(width='100%')
        )
        self.prop_height.observe(self.update_size, 'value')
        
        # Элементы
        elements_box = widgets.HBox([
            widgets.Button(description='➕ Окно', layout=widgets.Layout(width='50%')),
            widgets.Button(description='➕ Дверь', layout=widgets.Layout(width='50%'))
        ])
        elements_box.children[0].on_click(self.add_window_to_room)
        elements_box.children[1].on_click(self.add_door_to_room)
        
        return widgets.VBox([
            widgets.HTML("<h3>Свойства комнаты</h3>"),
            self.room_info,
            widgets.HTML("<b>Позиция:</b>"),
            self.pos_x,
            self.pos_y,
            widgets.HTML("<b>Размеры:</b>"),
            self.prop_width,
            self.prop_height,
            widgets.HTML("<b>Добавить элементы:</b>"),
            elements_box
        ], layout=widgets.Layout(padding='10px'))
    
    def create_export_tab(self):
        """Вкладка экспорта и сохранения"""
        # Имя проекта
        self.project_name = widgets.Text(
            value='Мой проект',
            description='Имя:',
            layout=widgets.Layout(width='100%')
        )
        
        # Кнопки экспорта
        export_btns = widgets.VBox([
            widgets.Button(description='📷 Сохранить как PNG', 
                         button_style='primary'),
            widgets.Button(description='💾 Сохранить проект'),
            widgets.Button(description='📂 Загрузить проект'),
            widgets.Button(description='📊 Отчет в PDF')
        ])
        
        export_btns.children[0].on_click(self.export_png)
        export_btns.children[1].on_click(self.save_project)
        export_btns.children[2].on_click(self.load_project)
        export_btns.children[3].on_click(self.generate_report)
        
        return widgets.VBox([
            widgets.HTML("<h3>Экспорт и сохранение</h3>"),
            self.project_name,
            export_btns
        ], layout=widgets.Layout(padding='10px'))
    
    def toggle_grid(self, value):
        """Включение/выключение сетки"""
        self.show_grid = value
        self.update_display()
    
    def toggle_snap(self, value):
        """Включение/выключение привязки к сетке"""
        self.snap_to_grid = value
    
    def create_project(self, btn):
        """Создание нового проекта"""
        self.house_width = self.width_slider.value
        self.house_height = self.height_slider.value
        self.rooms = []
        self.selected_room = None
        self.update_room_list()
        self.update_display()
        self.save_to_history()
        self.update_stats()
        
        with self.output:
            clear_output(wait=True)
            print(f"✅ Создан новый проект {self.house_width} x {self.house_height} м")
    
    def load_preset(self, preset):
        """Загрузка пресета"""
        if preset:
            self.width_slider.value = preset['w']
            self.height_slider.value = preset['h']
    
    def add_room(self, btn):
        """Добавление комнаты"""
        name = self.room_name.value
        width = self.room_width.value
        height = self.room_height.value
        
        # Поиск свободного места
        pos = self.find_free_space(width, height)
        
        if not pos:
            with self.output:
                clear_output(wait=True)
                print("❌ Нет свободного места для комнаты")
            return
        
        room = Room(name, width, height, pos[0], pos[1])
        self.rooms.append(room)
        self.selected_room = room
        self.update_room_list()
        self.update_display()
        self.save_to_history()
        self.update_stats()
        
        with self.output:
            clear_output(wait=True)
            print(f"✅ Добавлена комната: {name} ({width}x{height} м, {room.area():.1f} м²)")
    
    def find_free_space(self, width, height):
        """Поиск свободного места для новой комнаты"""
        if not self.rooms:
            return (0, 0)
        
        # Пробуем разместить справа или сверху
        for y in np.arange(0, self.house_height - height, 0.5):
            for x in np.arange(0, self.house_width - width, 0.5):
                if self.is_space_free(x, y, width, height):
                    return (x, y)
        
        # Пробуем с меньшим шагом
        for y in np.arange(0, self.house_height - height, 0.1):
            for x in np.arange(0, self.house_width - width, 0.1):
                if self.is_space_free(x, y, width, height):
                    return (x, y)
        
        return None
    
    def is_space_free(self, x, y, width, height):
        """Проверка свободного места"""
        for room in self.rooms:
            if (x < room.x + room.width and
                x + width > room.x and
                y < room.y + room.height and
                y + height > room.y):
                return False
        return True
    
    def select_room(self, change):
        """Выбор комнаты из списка"""
        if change['new']:
            for room in self.rooms:
                if f"{room.name} ({room.area():.1f} м²)" == change['new']:
                    self.selected_room = room
                    self.update_properties()
                    break
    
    def update_properties(self):
        """Обновление панели свойств"""
        if self.selected_room:
            self.room_info.value = f"""
            <div class='info-box'>
                <b>{self.selected_room.name}</b><br>
                Площадь: {self.selected_room.area():.1f} м²<br>
                Окон: {len(self.selected_room.windows)}<br>
                Дверей: {len(self.selected_room.doors)}
            </div>
            """
            
            self.pos_x.disabled = False
            self.pos_y.disabled = False
            self.prop_width.disabled = False
            self.prop_height.disabled = False
            
            self.pos_x.max = self.house_width - self.selected_room.width
            self.pos_y.max = self.house_height - self.selected_room.height
            self.prop_width.max = self.house_width - self.selected_room.x
            self.prop_height.max = self.house_height - self.selected_room.y
            
            self.pos_x.value = self.selected_room.x
            self.pos_y.value = self.selected_room.y
            self.prop_width.value = self.selected_room.width
            self.prop_height.value = self.selected_room.height
    
    def update_position(self, change):
        """Обновление позиции комнаты"""
        if self.selected_room and not self.drag_data['active']:
            old_x = self.selected_room.x
            old_y = self.selected_room.y
            
            self.selected_room.x = self.pos_x.value
            self.selected_room.y = self.pos_y.value
            
            # Проверка коллизий
            if self.check_collisions(self.selected_room):
                self.selected_room.x = old_x
                self.selected_room.y = old_y
                self.pos_x.value = old_x
                self.pos_y.value = old_y
                
                with self.output:
                    clear_output(wait=True)
                    print("❌ Пересечение с другой комнатой!")
            else:
                self.update_display()
                self.save_to_history()
    
    def update_size(self, change):
        """Обновление размера комнаты"""
        if self.selected_room:
            old_w = self.selected_room.width
            old_h = self.selected_room.height
            
            self.selected_room.width = self.prop_width.value
            self.selected_room.height = self.prop_height.value
            
            # Проверка коллизий и границ
            if (self.selected_room.x + self.selected_room.width > self.house_width or
                self.selected_room.y + self.selected_room.height > self.house_height or
                self.check_collisions(self.selected_room)):
                
                self.selected_room.width = old_w
                self.selected_room.height = old_h
                self.prop_width.value = old_w
                self.prop_height.value = old_h
                
                with self.output:
                    clear_output(wait=True)
                    print("❌ Невозможно изменить размер!")
            else:
                self.update_room_list()
                self.update_display()
                self.save_to_history()
    
    def check_collisions(self, room):
        """Проверка пересечений с другими комнатами"""
        for other in self.rooms:
            if other != room:
                if (room.x < other.x + other.width and
                    room.x + room.width > other.x and
                    room.y < other.y + other.height and
                    room.y + room.height > other.y):
                    return True
        return False
    
    def rename_room(self, btn):
        """Переименование комнаты"""
        if self.selected_room:
            new_name = self.room_name.value
            if new_name:
                self.selected_room.name = new_name
                self.update_room_list()
                self.update_properties()
                self.update_display()
                self.save_to_history()
    
    def delete_room(self, btn):
        """Удаление комнаты"""
        if self.selected_room:
            self.rooms.remove(self.selected_room)
            self.selected_room = None
            self.update_room_list()
            self.update_display()
            self.save_to_history()
            self.update_stats()
            
            # Сброс свойств
            self.room_info.value = "<div class='info-box'>Выберите комнату на плане или в списке</div>"
            self.pos_x.disabled = True
            self.pos_y.disabled = True
            self.prop_width.disabled = True
            self.prop_height.disabled = True
    
    def add_window_to_room(self, btn):
        """Добавление окна в комнату"""
        if self.selected_room:
            self.selected_room.add_window()
            self.update_display()
            self.save_to_history()
    
    def add_door_to_room(self, btn):
        """Добавление двери в комнату"""
        if self.selected_room:
            self.selected_room.add_door()
            self.update_display()
            self.save_to_history()
    
    def update_room_list(self):
        """Обновление списка комнат"""
        options = [f"{room.name} ({room.area():.1f} м²)" for room in self.rooms]
        self.room_list.options = options
    
    def clear_project(self):
        """Очистка проекта"""
        self.rooms = []
        self.selected_room = None
        self.update_room_list()
        self.update_display()
        self.save_to_history()
        self.update_stats()
    
    def save_to_history(self):
        """Сохранение состояния в историю"""
        # Удаляем состояния вперед по истории
        if self.history_index < len(self.history) - 1:
            self.history = self.history[:self.history_index + 1]
        
        # Сохраняем текущее состояние
        state = {
            'rooms': [room.to_dict() for room in self.rooms],
            'house_width': self.house_width,
            'house_height': self.house_height
        }
        self.history.append(state)
        self.history_index = len(self.history) - 1
        
        # Ограничиваем историю
        if len(self.history) > 20:
            self.history = self.history[-20:]
            self.history_index = len(self.history) - 1
    
    def undo(self):
        """Отмена действия"""
        if self.history_index > 0:
            self.history_index -= 1
            self.load_from_history()
    
    def redo(self):
        """Повтор действия"""
        if self.history_index < len(self.history) - 1:
            self.history_index += 1
            self.load_from_history()
    
    def load_from_history(self):
        """Загрузка состояния из истории"""
        state = self.history[self.history_index]
        self.house_width = state['house_width']
        self.house_height = state['house_height']
        self.rooms = [Room.from_dict(r) for r in state['rooms']]
        self.selected_room = None
        self.update_room_list()
        self.update_display()
        self.update_stats()
    
    def update_stats(self):
        """Обновление статистики"""
        total_area = sum(room.area() for room in self.rooms)
        free_area = self.house_width * self.house_height - total_area
        
        stats_html = f"""
        <div style='display: flex; justify-content: space-around; margin: 10px 0;'>
            <div class='stat-card'>
                <b>📏 Размеры:</b> {self.house_width} x {self.house_height} м
            </div>
            <div class='stat-card'>
                <b>📐 Общая площадь:</b> {self.house_width * self.house_height:.1f} м²
            </div>
            <div class='stat-card'>
                <b>🏠 Занято:</b> {total_area:.1f} м²
            </div>
            <div class='stat-card'>
                <b>⬜ Свободно:</b> {free_area:.1f} м²
            </div>
            <div class='stat-card'>
                <b>🚪 Комнат:</b> {len(self.rooms)}
            </div>
        </div>
        """
        self.stats.value = stats_html
    
    def update_display(self):
        """Обновление отображения плана"""
        with self.output:
            clear_output(wait=True)
            
            fig, ax = plt.subplots(1, figsize=(12, 8))
            
            # Внешние стены
            house = patches.Rectangle(
                (0, 0), self.house_width, self.house_height,
                linewidth=3, edgecolor='black', facecolor='none',
                label=f'Проект: {self.house_width} x {self.house_height} м'
            )
            ax.add_patch(house)
            
            # Сетка
            if self.show_grid:
                for i in np.arange(0, self.house_width + 0.1, 0.5):
                    ax.axvline(i, color='lightgray', linestyle='--', alpha=0.5, linewidth=0.5)
                for i in np.arange(0, self.house_height + 0.1, 0.5):
                    ax.axhline(i, color='lightgray', linestyle='--', alpha=0.5, linewidth=0.5)
                
                # Метки сетки
                for i in range(int(self.house_width) + 1):
                    ax.text(i, -0.3, str(i), ha='center', va='top', fontsize=8, color='gray')
                for i in range(int(self.house_height) + 1):
                    ax.text(-0.3, i, str(i), ha='right', va='center', fontsize=8, color='gray')
            
            # Комнаты
            for room in self.rooms:
                self.draw_room(ax, room)
            
            # Настройка осей
            ax.set_xlim(-0.5, self.house_width + 0.5)
            ax.set_ylim(-0.5, self.house_height + 0.5)
            ax.set_aspect('equal')
            ax.set_xlabel('Метры', fontsize=12)
            ax.set_ylabel('Метры', fontsize=12)
            ax.set_title('План помещения', fontsize=14, fontweight='bold')
            ax.grid(True, alpha=0.2)
            
            # Размеры
            if self.show_dimensions:
                # Горизонтальный размер
                ax.annotate('', xy=(0, -0.2), xytext=(self.house_width, -0.2),
                          arrowprops=dict(arrowstyle='<->', color='black'))
                ax.text(self.house_width/2, -0.4, f'{self.house_width} м',
                       ha='center', va='top', fontsize=10, fontweight='bold')
                
                # Вертикальный размер
                ax.annotate('', xy=(-0.2, 0), xytext=(-0.2, self.house_height),
                          arrowprops=dict(arrowstyle='<->', color='black'))
                ax.text(-0.4, self.house_height/2, f'{self.house_height} м',
                       ha='right', va='center', fontsize=10, fontweight='bold', rotation=90)
            
            plt.tight_layout()
            plt.show()
            
            # Подключаем обработчики событий
            self.fig = fig
            self.ax = ax
            self.connect_events()
            
            self.update_stats()
    
    def draw_room(self, ax, room):
        """Отрисовка комнаты"""
        # Основной прямоугольник
        rect = patches.Rectangle(
            (room.x, room.y), room.width, room.height,
            linewidth=2, edgecolor='black', facecolor=room.color,
            alpha=0.7, label=room.name
        )
        ax.add_patch(rect)
        
        # Название и площадь
        cx = room.x + room.width/2
        cy = room.y + room.height/2
        ax.text(cx, cy, f"{room.name}\n{room.area():.1f}м²",
               ha='center', va='center', fontsize=9,
               bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
        
        # Размеры
        ax.text(cx, room.y - 0.1, f"{room.width}м",
               ha='center', va='top', fontsize=8)
        ax.text(room.x - 0.1, cy, f"{room.height}м",
               ha='right', va='center', fontsize=8)
        
        # Окна
        for i, window in enumerate(room.windows):
            wx = room.x + window['x'] * room.width - window['width']/2
            wy = room.y + window['y'] * room.height - window['height']/2
            win_rect = patches.Rectangle(
                (wx, wy), window['width'], window['height'],
                facecolor='white', edgecolor='blue', linewidth=2
            )
            ax.add_patch(win_rect)
        
        # Двери
        for i, door in enumerate(room.doors):
            dx = room.x + door['x'] * room.width
            dy = room.y + door['y'] * room.height
            # Рисуем дверь как дугу
            door_arc = patches.Arc(
                (dx, dy), door['width'], door['height'],
                angle=0, theta1=0, theta2=90,
                edgecolor='brown', linewidth=2
            )
            ax.add_patch(door_arc)
    
    def connect_events(self):
        """Подключение обработчиков событий"""
        def on_press(event):
            if event.inaxes:
                for room in self.rooms:
                    if (room.x <= event.xdata <= room.x + room.width and
                        room.y <= event.ydata <= room.y + room.height):
                        self.selected_room = room
                        self.drag_data['active'] = True
                        self.drag_data['room'] = room
                        self.drag_data['start_x'] = event.xdata - room.x
                        self.drag_data['start_y'] = event.ydata - room.y
                        self.update_properties()
                        break
        
        def on_motion(event):
            if self.drag_data['active'] and event.inaxes:
                room = self.drag_data['room']
                new_x = event.xdata - self.drag_data['start_x']
                new_y = event.ydata - self.drag_data['start_y']
                
                # Привязка к сетке
                if self.snap_to_grid:
                    new_x = round(new_x * 2) / 2
                    new_y = round(new_y * 2) / 2
                
                # Проверка границ
                if 0 <= new_x <= self.house_width - room.width:
                    old_x = room.x
                    room.x = new_x
                    if self.check_collisions(room):
                        room.x = old_x
                
                if 0 <= new_y <= self.house_height - room.height:
                    old_y = room.y
                    room.y = new_y
                    if self.check_collisions(room):
                        room.y = old_y
                
                self.update_display()
        
        def on_release(event):
            if self.drag_data['active']:
                self.drag_data['active'] = False
                self.save_to_history()
        
        self.fig.canvas.mpl_connect('button_press_event', on_press)
        self.fig.canvas.mpl_connect('motion_notify_event', on_motion)
        self.fig.canvas.mpl_connect('button_release_event', on_release)
    
    def export_png(self, btn):
        """Экспорт в PNG"""
        try:
            # Создаем высококачественное изображение
            fig, ax = plt.subplots(1, figsize=(15, 10), dpi=100)
            
            # Отрисовка (аналогично update_display)
            house = patches.Rectangle(
                (0, 0), self.house_width, self.house_height,
                linewidth=3, edgecolor='black', facecolor='none'
            )
            ax.add_patch(house)
            
            for room in self.rooms:
                self.draw_room(ax, room)
            
            ax.set_xlim(-0.5, self.house_width + 0.5)
            ax.set_ylim(-0.5, self.house_height + 0.5)
            ax.set_aspect('equal')
            ax.set_xlabel('Метры', fontsize=14)
            ax.set_ylabel('Метры', fontsize=14)
            ax.set_title(f'Проект: {self.project_name.value}', fontsize=16, fontweight='bold')
            ax.grid(True, alpha=0.3)
            
            plt.tight_layout()
            
            # Сохраняем в буфер
            buf = io.BytesIO()
            plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
            buf.seek(0)
            
            # Отображаем для скачивания
            from IPython.display import display as ip_display
            ip_display(Image.open(buf))
            
            # Создаем ссылку для скачивания
            import base64
            buf.seek(0)
            img_str = base64.b64encode(buf.read()).decode()
            
            download_link = f"""
            <a href="data:image/png;base64,{img_str}" 
               download="{self.project_name.value}.png"
               style="display: inline-block; padding: 10px 20px; 
                      background-color: #27ae60; color: white; 
                      text-decoration: none; border-radius: 5px;">
                📥 Скачать PNG
            </a>
            """
            
            display(HTML(download_link))
            plt.close()
            
        except Exception as e:
            print(f"Ошибка при экспорте: {e}")
    
    def save_project(self, btn):
        """Сохранение проекта"""
        project_data = {
            'name': self.project_name.value,
            'width': self.house_width,
            'height': self.house_height,
            'rooms': [room.to_dict() for room in self.rooms],
            'date': datetime.now().isoformat()
        }
        
        # Сохраняем в JSON
        json_str = json.dumps(project_data, indent=2, ensure_ascii=False)
        
        # Создаем ссылку для скачивания
        import base64
        json_bytes = json_str.encode('utf-8')
        json_base64 = base64.b64encode(json_bytes).decode()
        
        download_link = f"""
        <a href="data:application/json;base64,{json_base64}" 
           download="{self.project_name.value}.json"
           style="display: inline-block; padding: 10px 20px; 
                  background-color: #3498db; color: white; 
                  text-decoration: none; border-radius: 5px;">
            💾 Скачать проект
        </a>
        """
        
        display(HTML(download_link))
    
    def load_project(self, btn):
        """Загрузка проекта (требуется загрузка файла)"""
        from google.colab import files
        
        print("Загрузите файл проекта (.json):")
        uploaded = files.upload()
        
        for filename in uploaded.keys():
            try:
                data = json.loads(uploaded[filename].decode('utf-8'))
                self.house_width = data['width']
                self.house_height = data['height']
                self.project_name.value = data['name']
                self.rooms = [Room.from_dict(r) for r in data['rooms']]
                self.selected_room = None
                self.update_room_list()
                self.update_display()
                self.save_to_history()
                print(f"✅ Проект '{data['name']}' загружен")
            except Exception as e:
                print(f"❌ Ошибка загрузки: {e}")
    
    def generate_report(self, btn):
        """Генерация отчета"""
        total_area = self.house_width * self.house_height
        used_area = sum(room.area() for room in self.rooms)
        
        report = f"""
        <div style="font-family: Arial; padding: 20px;">
            <h2>Отчет по проекту: {self.project_name.value}</h2>
            <p>Дата: {datetime.now().strftime('%d.%m.%Y %H:%M')}</p>
            
            <h3>Общая информация</h3>
            <ul>
                <li>Размеры: {self.house_width} x {self.house_height} м</li>
                <li>Общая площадь: {total_area:.1f} м²</li>
                <li>Использовано: {used_area:.1f} м² ({used_area/total_area*100:.1f}%)</li>
                <li>Свободно: {total_area - used_area:.1f} м²</li>
                <li>Количество комнат: {len(self.rooms)}</li>
            </ul>
            
            <h3>Комнаты</h3>
            <table border="1" style="border-collapse: collapse; width: 100%;">
                <tr>
                    <th>Название</th>
                    <th>Размеры (м)</th>
                    <th>Площадь (м²)</th>
                    <th>Окна</th>
                    <th>Двери</th>
                </tr>
        """
        
        for room in self.rooms:
            report += f"""
                <tr>
                    <td>{room.name}</td>
                    <td>{room.width} x {room.height}</td>
                    <td>{room.area():.1f}</td>
                    <td>{len(room.windows)}</td>
                    <td>{len(room.doors)}</td>
                </tr>
            """
        
        report += """
            </table>
        </div>
        """
        
        display(HTML(report))
    
    def display(self):
        """Отображение интерфейса"""
        display(self.ui)
        display(self.stats)
        self.update_display()

# Создание и запуск планировщика
print("🏗️ Запуск Архитектурного планировщика...")
planner = ArchitecturalPlanner()
planner.display()
