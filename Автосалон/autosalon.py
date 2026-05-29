import pandas as pd          # Работа с таблицами данных
import json                 # Работа с JSON файлами
import datetime             # Работа с датами и временем
import logging              # Система логирования
import os                   # Работа с файловой системой
import sys                  # Системные функции
from typing import Dict, Optional  # Типизация
import matplotlib.pyplot as plt    # Построение графиков
from pathlib import Path    # Современная работа с путями
import schedule             # Планировщик задач
import time                 # Пауза и время

# Создаём необходимые папки для проекта
for path in ['logs', 'data', 'reports']:
    Path(path).mkdir(exist_ok=True)

# Настраиваем логирование (в файл и консоль)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s',
    handlers=[
        logging.FileHandler('logs/autosalon.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

class CarDealership:
    """Основной класс автосалона - управление инвентарём и продажами"""
    DATA_FILE = 'data/inventory.csv'  # Файл с данными об автомобилях
    
    def __init__(self):
        """Инициализация: загрузка данных из файла или создание примера"""
        self.df = self._load_or_create_data()
        logging.info(f"Загружено {len(self.df)} автомобилей")

    def _load_or_create_data(self) -> pd.DataFrame:
        """Загрузка данных из CSV или создание примера"""
        try:
            if os.path.exists(self.DATA_FILE):
                df = pd.read_csv(self.DATA_FILE)
                self._validate_columns(df)  # Проверяем структуру
                return df
            else:
                logging.info("Создаём базу с примерами")
                df = pd.DataFrame(self.SAMPLE_DATA)
                df.to_csv(self.DATA_FILE, index=False)
                return df
        except Exception as e:
            logging.error(f"Ошибка данных: {e}")
            return pd.DataFrame(self.SAMPLE_DATA)

    # Примерные данные для демонстрации
    SAMPLE_DATA = [  
        {'id':1, 'brand':'Toyota', 'model':'Camry', 'year':2023, 'price':2850000, 'status':'продан', 'sale_date':'2026-02-25', 'sale_price':2800000},
        {'id':2, 'brand':'Hyundai', 'model':'Solaris', 'year':2024, 'price':1950000, 'status':'продан', 'sale_date':'2026-01-10', 'sale_price':1880000},
        {'id':3, 'brand':'Toyota', 'model':'RAV4', 'year':2023, 'price':3500000, 'status':'продан', 'sale_date':'2026-03-15', 'sale_price':3400000},
    ]

    def _validate_columns(self, df: pd.DataFrame) -> None:
        """Проверка наличия всех необходимых колонок"""
        required = ['id', 'brand', 'model', 'year', 'price', 'status', 'sale_date', 'sale_price']
        missing = [col for col in required if col not in df.columns]
        if missing:
            raise ValueError(f"Отсутствуют колонки: {missing}")

    def save(self) -> None:
        """Сохранение данных в CSV файл"""
        try:
            self.df.to_csv(self.DATA_FILE, index=False)
            logging.info("Данные сохранены")
        except Exception as e:
            logging.error(f"Ошибка сохранения: {e}")

    def add_car(self, brand: str, model: str, year: int, price: float) -> bool:
        """Добавление нового автомобиля в инвентарь"""
        # Валидация входных данных
        if price <= 0 or not (1900 <= year <= 2027):
            print("Ошибка: цена > 0, год 1900-2027")
            return False

        # Генерация нового ID
        new_id = self.df['id'].max() + 1 if not self.df.empty else 1
        new_car = pd.DataFrame([{
            'id': new_id, 'brand': brand.title(), 'model': model.title(),
            'year': year, 'price': price, 'status': 'в наличии',
            'sale_date': None, 'sale_price': None
        }])
        
        # Добавление в таблицу и сохранение
        self.df = pd.concat([self.df, new_car], ignore_index=True)
        self.save()
        print(f"Добавлен {brand} {model} ({year}, {price:,.0f} руб)")
        return True

    def sell_car(self, car_id: int, sale_price: float) -> bool:
        """Продажа автомобиля по ID"""
        mask = self.df['id'] == car_id
        if not mask.any():
            print(f"ID {car_id} не найден")
            return False

        row = self.df[mask].iloc[0]
        if row['status'] != 'в наличии':
            print("Уже продан")
            return False

        if sale_price <= 0:
            print("Цена продажи > 0")
            return False

        # Обновление статуса и данных продажи
        self.df.loc[mask, 'status'] = 'продан'
        self.df.loc[mask, 'sale_date'] = pd.Timestamp.now().normalize().strftime('%Y-%m-%d')  
        self.df.loc[mask, 'sale_price'] = sale_price
        self.save()
        profit = sale_price - row['price']
        print(f"Продан ID={car_id} за {sale_price:,.0f} руб (прибыль: {profit:,.0f} руб)")
        return True

    def list_available(self) -> None:
        """Вывод списка доступных автомобилей"""
        available = self.df[self.df['status'] == 'в наличии'][['id', 'brand', 'model', 'year', 'price']]
        if available.empty:
            print("Нет автомобилей в наличии")
        else:
            print("\nВ НАЛИЧИИ:")
            print(available.to_string(index=False, float_format='%.0f'))
            print(f"Всего: {len(available)} шт.")

    def sales_report(self, period: str = 'all') -> Dict:  
        """Генерация отчёта по продажам с фильтрацией по периоду"""
        sold = self.df[self.df['status'] == 'продан'].copy()
        
        # Фильтрация по периоду (месяц/квартал)
        if period != 'all' and not sold.empty:
            try:
                sold['sale_date'] = pd.to_datetime(sold['sale_date'], errors='coerce')
                cutoff = pd.Timestamp.now() - pd.Timedelta(days=30 if period=='month' else 90)
                mask = (sold['sale_date'] >= cutoff) & (sold['sale_date'].notna())
                sold = sold[mask].copy()
            except Exception as e:
                logging.error(f"Ошибка фильтрации {period}: {e}")

        # Расчёт ключевых метрик
        metrics = {
            'total_sold': len(sold),
            'revenue': float(sold['sale_price'].sum() or 0),
            'avg_price': float(sold['sale_price'].mean() or 0),
            'profit': float((sold['sale_price'] - sold['price']).sum() or 0),
            'top_brands': sold['brand'].value_counts().head(3).to_dict() if not sold.empty else {},
            'avg_age': float(sold['year'].mean() or 0)
        }
        return metrics

    def print_report(self, period: str = 'all') -> None:
        """Красивый вывод отчёта в консоль"""
        report = self.sales_report(period)
        print(f"\nОТЧЁТ ПРОДАЖ ({period.upper()})")
        print(f"  Всего продано: {report['total_sold']}")
        print(f"  Выручка:       {report['revenue']:,.0f} руб")
        print(f"  Прибыль:       {report['profit']:,.0f} руб")
        print(f"  Средняя цена:  {report['avg_price']:,.0f} руб")
        print(f"  Топ марки:     {report['top_brands']}")
        print(f"  Ср. возраст:   {report['avg_age']:.0f} г.")

    def export_json(self) -> None:
        """Экспорт отчёта в JSON файл"""
        report = self.sales_report()
        with open('reports/report.json', 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print("JSON сохранён")

    def export_excel(self) -> None:
        """Экспорт данных и отчёта в Excel (2 листа)"""
        with pd.ExcelWriter('reports/autosalon.xlsx', engine='openpyxl') as writer:
            self.df.to_excel(writer, sheet_name='Инвентарь', index=False)
            report_df = pd.DataFrame([self.sales_report()]).T
            report_df.to_excel(writer, sheet_name='Отчёт')
        print("Excel сохранён (2 листа)")

    def plot_dashboard(self) -> None:
        """Создание дашборда с графиками (столбцы + круговая диаграмма)"""
        sold = self.df[self.df['status'] == 'продан'].copy()
        if sold.empty:
            print("Нет данных для графиков")
            return

        sold['sale_date'] = pd.to_datetime(sold['sale_date'], errors='coerce')
        sold = sold.dropna(subset=['sale_date'])
        
        if sold.empty:
            print("Нет корректных дат")
            return

        # Группировка по месяцам и брендам
        monthly = sold.groupby(sold['sale_date'].dt.to_period('M')).size()
        brands = sold['brand'].value_counts().head(5)

        # Создание графиков
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
        
        ax1.bar(range(len(monthly)), monthly.values, color='steelblue')
        ax1.set_title('Продажи по месяцам')
        ax1.set_xlabel('Месяц')
        ax1.set_ylabel('Количество')
        
        ax2.pie(brands.values, labels=brands.index, autopct='%1.1f%%')
        ax2.set_title('Доля продаж по маркам')

        plt.tight_layout()
        plt.savefig('reports/dashboard.png', dpi=300, bbox_inches='tight')
        plt.show()
        print("Дашборд сохранён")

    def auto_report(self):
        """Автоматический отчёт (месячный + JSON)"""
        print(f"\nАвтоотчёт ({datetime.datetime.now().strftime('%Y-%m-%d %H:%M')})")
        self.print_report('month')
        self.export_json()
        logging.info("Автоотчёт выполнен")

    def start_scheduler(self):
        """Запуск планировщика автоматических отчётов"""
        print("Планировщик запущен. Отчёты:")
        print("- Ежедневно в 18:00: полный отчёт")
        print("- Еженедельно в понедельник 09:00: квартал + дашборд")
        
        # Назначение задач
        schedule.every().day.at("18:00").do(self.auto_report)
        schedule.every().monday.at("09:00").do(lambda: [self.print_report('quarter'), self.plot_dashboard()])
        
        # Бесконечный цикл планировщика
        while True:
            schedule.run_pending()
            time.sleep(60)

def main():
    """Главное меню программы"""
    salon = CarDealership()
    
    while True:
        print("\n" + "=" * 80)
        print("АВТОСАЛОН")
        print("1. Список в наличии      5. JSON отчёт")
        print("2. Добавить авто         6. Excel + Графики")
        print("3. Продать авто         7. Запуск планировщика")
        print("4. Отчёт продаж         0. Выход")
        print("=" * 70)
        
        choice = input("Выбор: ").strip()
        
        if choice == '1':
            salon.list_available()
        elif choice == '2':
            salon.add_car(
                input("Марка: "), input("Модель: "),
                int(input("Год: ")), float(input("Цена (руб): "))
            )
        elif choice == '3':
            salon.sell_car(int(input("ID: ")), float(input("Цена продажи: ")))
        elif choice == '4':
            period = input("Период [all/month/quarter]: ").strip() or 'all'
            salon.print_report(period)
        elif choice == '5':
            salon.export_json()
        elif choice == '6':
            salon.export_excel()
            salon.plot_dashboard()
        elif choice == '7':
            salon.start_scheduler()
        elif choice == '0':
            print("До свидания!")
            break
        else:
            print("Неверный выбор")

if __name__ == "__main__":
    main()  # Запуск программы