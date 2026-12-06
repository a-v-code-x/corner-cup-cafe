from datetime import date, time, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.database.models import (
    AdminUser,
    ContactMessage,
    MenuCategory,
    MenuItem,
    Reservation,
    RestaurantSettings,
)


def seed_initial_data(db: Session) -> None:
    """Populate initial demo settings, admin account, menu, and sample records if empty."""
    settings = get_settings()

    if not db.query(AdminUser).first():
        admin = AdminUser(
            email=settings.ADMIN_EMAIL.lower(),
            password_hash=hash_password(settings.ADMIN_PASSWORD),
            is_active=True,
        )
        db.add(admin)

    if not db.query(RestaurantSettings).first():
        demo_settings = RestaurantSettings(
            id=1,
            business_name="The Corner Cup Café",
            tagline="Small-batch espresso, sourdough bakes & unhurried neighborhood plates.",
            logo_url=None,
            address="18 Maple Corner, Indiranagar 12th Main, Bengaluru 560038",
            map_url="https://maps.google.com/?q=Indiranagar+12th+Main+Bengaluru",
            phone="+91 98765 43210",
            whatsapp_number="919876543210",
            email="hello@cornercup.demo",
            opening_hours=[
                {"days": "Monday – Friday", "hours": "8:00 AM – 10:00 PM"},
                {"days": "Saturday – Sunday", "hours": "7:30 AM – 11:00 PM"},
            ],
            social_links={
                "instagram": "https://instagram.com",
                "facebook": "https://facebook.com",
            },
            currency_symbol="₹",
            theme_colors={
                "accent": "#B8502A",
                "accent_hover": "#963E1E",
                "background": "#FAF7F2",
                "surface": "#FFFFFF",
                "text": "#231F1D",
                "secondary": "#4E6B52",
            },
            is_demo=True,
        )
        db.add(demo_settings)

    if not db.query(MenuCategory).first():
        categories_data = [
            ("Coffee", 1, True),
            ("Tea", 2, True),
            ("Starters", 3, True),
            ("Main Course", 4, True),
            ("Desserts", 5, True),
            ("Beverages", 6, True),
        ]
        category_map = {}
        for name, order, active in categories_data:
            cat = MenuCategory(name=name, display_order=order, is_active=active)
            db.add(cat)
            db.flush()
            category_map[name] = cat.id

        menu_items_data = [
            {
                "category": "Coffee",
                "name": "House Velvety Flat White",
                "description": "Double ristretto of Chikmagalur single-origin Arabica textured with silky steamed farm milk.",
                "price": Decimal("220.00"),
                "image_url": "/assets/images/coffee-latte.svg",
                "is_vegetarian": True,
                "is_featured": True,
                "is_available": True,
                "display_order": 1,
            },
            {
                "category": "Coffee",
                "name": "Pour-Over V60 Single Estate",
                "description": "Hand-brewed light-medium roast with bright notes of roasted hazelnut, orange zest, and cocoa.",
                "price": Decimal("240.00"),
                "image_url": "/assets/images/about-barista-craft.svg",
                "is_vegetarian": True,
                "is_featured": False,
                "is_available": True,
                "display_order": 2,
            },
            {
                "category": "Tea",
                "name": "Cardamom & Ginger Masala Chai",
                "description": "Assam orthodox tea simmered slow with crushed green cardamom, fresh ginger, and jaggery.",
                "price": Decimal("170.00"),
                "image_url": "/assets/images/tea-spiced-chai.svg",
                "is_vegetarian": True,
                "is_featured": True,
                "is_available": True,
                "display_order": 1,
            },
            {
                "category": "Tea",
                "name": "Roasted Hojicha Oat Latte",
                "description": "Toasted Kyoto green tea whisked with creamy oat milk and a subtle hint of Madagascar vanilla.",
                "price": Decimal("250.00"),
                "image_url": "/assets/images/tea-spiced-chai.svg",
                "is_vegetarian": True,
                "is_featured": False,
                "is_available": True,
                "display_order": 2,
            },
            {
                "category": "Starters",
                "name": "Sourdough Avocado & Whipped Ricotta",
                "description": "Char-grilled 48-hour country sourdough topped with smashed avocado, house ricotta, poached egg, and chili sesame crunch.",
                "price": Decimal("380.00"),
                "image_url": "/assets/images/starter-sourdough-toast.svg",
                "is_vegetarian": True,
                "is_featured": True,
                "is_available": True,
                "display_order": 1,
            },
            {
                "category": "Starters",
                "name": "Roasted Tomato & Basil Velouté",
                "description": "Slow-roasted heirloom tomatoes blended with sweet basil oil, served with garlic herb sourdough croutons.",
                "price": Decimal("290.00"),
                "image_url": "/assets/images/starter-sourdough-toast.svg",
                "is_vegetarian": True,
                "is_featured": False,
                "is_available": True,
                "display_order": 2,
            },
            {
                "category": "Main Course",
                "name": "Wild Mushroom & Thyme Tagliatelle",
                "description": "Fresh hand-cut ribbons tossed with seared cremini and oyster mushrooms, roasted garlic butter, thyme, and aged parmesan.",
                "price": Decimal("520.00"),
                "image_url": "/assets/images/main-mushroom-pasta.svg",
                "is_vegetarian": True,
                "is_featured": True,
                "is_available": True,
                "display_order": 1,
            },
            {
                "category": "Main Course",
                "name": "Smoked Herb Chicken Brioche Melt",
                "description": "Pulled herb-roasted chicken, caramelized onions, aged cheddar, and grain mustard aioli on toasted house brioche.",
                "price": Decimal("490.00"),
                "image_url": "/assets/images/main-mushroom-pasta.svg",
                "is_vegetarian": False,
                "is_featured": False,
                "is_available": True,
                "display_order": 2,
            },
            {
                "category": "Desserts",
                "name": "Cultured Butter Croissant & Fig Tart",
                "description": "Laminated 27-layer French butter pastry baked golden each morning, paired with seasonal almond fig frangipane.",
                "price": Decimal("280.00"),
                "image_url": "/assets/images/dessert-croissant-tart.svg",
                "is_vegetarian": True,
                "is_featured": True,
                "is_available": True,
                "display_order": 1,
            },
            {
                "category": "Desserts",
                "name": "Burnt Basque Espresso Cheesecake",
                "description": "Creamy caramelized cheesecake infused with a light espresso crema, served chilled.",
                "price": Decimal("340.00"),
                "image_url": "/assets/images/dessert-croissant-tart.svg",
                "is_vegetarian": True,
                "is_featured": False,
                "is_available": True,
                "display_order": 2,
            },
            {
                "category": "Beverages",
                "name": "Valencia Orange Espresso Tonic",
                "description": "Chilled single-origin espresso layered over botanical tonic water, charred orange peel, and fresh rosemary.",
                "price": Decimal("260.00"),
                "image_url": "/assets/images/beverage-iced-tonic.svg",
                "is_vegetarian": True,
                "is_featured": True,
                "is_available": True,
                "display_order": 1,
            },
            {
                "category": "Beverages",
                "name": "Seasonal Mango Hibiscus Cooler",
                "description": "Cold-steeped hibiscus blossoms shaken with Alphonso mango nectar and sparkling mineral water.",
                "price": Decimal("240.00"),
                "image_url": "/assets/images/beverage-iced-tonic.svg",
                "is_vegetarian": True,
                "is_featured": False,
                "is_available": False,  # Hidden by default to demonstrate unavailable item handling
                "display_order": 2,
            },
        ]

        for item in menu_items_data:
            db.add(
                MenuItem(
                    category_id=category_map[item["category"]],
                    name=item["name"],
                    description=item["description"],
                    price=item["price"],
                    image_url=item["image_url"],
                    is_vegetarian=item["is_vegetarian"],
                    is_featured=item["is_featured"],
                    is_available=item["is_available"],
                    display_order=item["display_order"],
                )
            )

    if not db.query(Reservation).first():
        today = date.today()
        sample_reservations = [
            Reservation(
                customer_name="Aarav Sharma",
                phone="9876501234",
                email="aarav.demo@example.com",
                reservation_date=today + timedelta(days=2),
                reservation_time=time(19, 30),
                guest_count=4,
                special_request="Window-side seating if available",
                status="pending",
            ),
            Reservation(
                customer_name="Meera Nair",
                phone="9820011223",
                email="meera.demo@example.com",
                reservation_date=today + timedelta(days=1),
                reservation_time=time(10, 30),
                guest_count=2,
                special_request="Quiet corner table for morning coffee",
                status="confirmed",
            ),
            Reservation(
                customer_name="Rohan Kapoor",
                phone="9811122334",
                email=None,
                reservation_date=today,
                reservation_time=time(13, 0),
                guest_count=3,
                special_request="One dairy-free option appreciated",
                status="completed",
            ),
        ]
        db.add_all(sample_reservations)

    if not db.query(ContactMessage).first():
        sample_messages = [
            ContactMessage(
                name="Priya Menon",
                email="priya.demo@example.com",
                phone="9845098450",
                message="Hello! Do you host small Sunday morning book-club brunches for around 10 guests?",
                is_read=False,
            ),
            ContactMessage(
                name="Vikram Joshi",
                email="vikram.demo@example.com",
                phone=None,
                message="Loved your sourdough avocado tartine last weekend. Do you sell whole loaves to take home?",
                is_read=True,
            ),
        ]
        db.add_all(sample_messages)

    db.commit()
