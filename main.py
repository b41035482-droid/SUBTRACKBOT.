
import asyncio
import logging
from datetime import datetime, timezone

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton
)
from aiogram.exceptions import (
    TelegramAPIError,
    TelegramBadRequest
)

from config import BOT_TOKEN, ADMIN_ID, validate_config
import database


# =========================================
# CONFIGURATION
# =========================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)

logger = logging.getLogger("SUBTRACK")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


# =========================================
# DATABASE EXECUTOR
# =========================================

async def db_call(function, *args):
    """Execute synchronous Supabase calls safely."""

    return await asyncio.to_thread(
        function,
        *args
    )


# =========================================
# KEYBOARDS
# =========================================

def main_keyboard():

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="💎 عرض الباقات",
                    callback_data="plans"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📊 اشتراكي",
                    callback_data="my_subscription"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🔄 تجديد الاشتراك",
                    callback_data="renew"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📞 الدعم الفني",
                    callback_data="support"
                )
            ]
        ]
    )


def back_keyboard():

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔙 القائمة الرئيسية",
                    callback_data="home"
                )
            ]
        ]
    )


def admin_keyboard():

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📦 إدارة الباقات",
                    callback_data="admin_plans"
                )
            ],
            [
                InlineKeyboardButton(
                    text="👥 المشتركين",
                    callback_data="admin_users"
                )
            ],
            [
                InlineKeyboardButton(
                    text="💳 المدفوعات",
                    callback_data="admin_payments"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📈 الإحصائيات",
                    callback_data="admin_stats"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🏠 القائمة الرئيسية",
                    callback_data="home"
                )
            ]
        ]
    )


def plans_keyboard(plans):

    buttons = []

    for plan in plans:

        buttons.append([
            InlineKeyboardButton(
                text=(
                    f"💎 {plan['name']} | "
                    f"{plan['price']} {plan['currency']}"
                ),
                callback_data=f"plan:{plan['id']}"
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            text="🔙 رجوع",
            callback_data="home"
        )
    ])

    return InlineKeyboardMarkup(
        inline_keyboard=buttons
    )


# =========================================
# SAFE MESSAGE EDIT
# =========================================

async def safe_edit(
    callback: CallbackQuery,
    text: str,
    keyboard=None
):

    try:

        await callback.message.edit_text(
            text,
            reply_markup=keyboard
        )

    except TelegramBadRequest as error:

        if "message is not modified" in str(error).lower():
            return

        logger.warning(
            "Message edit failed: %s",
            error
        )

        await callback.message.answer(
            text,
            reply_markup=keyboard
        )


# =========================================
# START
# =========================================

@dp.message(CommandStart())
async def start_handler(message: Message):

    user = message.from_user

    try:

        await db_call(
            database.register_user,
            user
        )

        text = (
            f"مرحباً {user.first_name} 👋\n\n"
            "أهلاً بك في SUBTRACK BOT.\n\n"
            "نظام إدارة الاشتراكات الخاصة.\n\n"
            "اختر الخدمة المطلوبة:"
        )

        await message.answer(
            text,
            reply_markup=main_keyboard()
        )

    except Exception:

        logger.exception(
            "User registration failed"
        )

        await message.answer(
            "حدث خطأ في الاتصال بالخادم.\n"
            "يرجى المحاولة لاحقاً."
        )


# =========================================
# SHOW PLANS
# =========================================

async def show_plans(callback: CallbackQuery):

    try:

        plans = await db_call(
            database.get_active_plans
        )

        if not plans:

            await safe_edit(
                callback,
                "حالياً لا توجد باقات متاحة.",
                back_keyboard()
            )

            return

        await safe_edit(
            callback,
            "💎 الباقات المتاحة\n\n"
            "اختر الباقة المناسبة لك:",
            plans_keyboard(plans)
        )

    except Exception:

        logger.exception(
            "Loading plans failed"
        )

        await safe_edit(
            callback,
            "تعذر تحميل الباقات.\n"
            "حاول مرة أخرى لاحقاً.",
            back_keyboard()
        )


@dp.callback_query(F.data == "plans")
async def plans_handler(callback: CallbackQuery):

    await callback.answer()

    await show_plans(callback)


# =========================================
# PLAN DETAILS
# =========================================

@dp.callback_query(F.data.startswith("plan:"))
async def plan_details_handler(
    callback: CallbackQuery
):

    await callback.answer()

    plan_id = callback.data.split(":", 1)[1]

    try:

        plan = await db_call(
            database.get_plan,
            plan_id
        )

        if not plan:

            await safe_edit(
                callback,
                "هذه الباقة غير متاحة حالياً.",
                back_keyboard()
            )

            return

        text = (
            f"💎 الباقة: {plan['name']}\n\n"
            f"⏳ المدة: {plan['duration_days']} يوم\n"
            f"💰 السعر: {plan['price']} "
            f"{plan['currency']}\n\n"
            "سيتم تفعيل طلب الدفع في المرحلة القادمة."
        )

        await safe_edit(
            callback,
            text,
            InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(
                            text="🔄 اختيار باقة أخرى",
                            callback_data="plans"
                        )
                    ],
                    [
                        InlineKeyboardButton(
                            text="🔙 القائمة الرئيسية",
                            callback_data="home"
                        )
                    ]
                ]
            )
        )

    except Exception:

        logger.exception(
            "Plan details failed"
        )

        await safe_edit(
            callback,
            "حدث خطأ أثناء تحميل تفاصيل الباقة.",
            back_keyboard()
        )


# =========================================
# SUBSCRIPTION STATUS
# =========================================

@dp.callback_query(F.data == "my_subscription")
async def subscription_handler(
    callback: CallbackQuery
):

    await callback.answer()

    try:

        subscription = await db_call(
            database.get_user_subscription,
            callback.from_user.id
        )

        if not subscription:

            text = (
                "📊 حالة اشتراكك\n\n"
                "ليس لديك اشتراك نشط حالياً.\n\n"
                "يمكنك استعراض الباقات والاشتراك."
            )

        else:

            expires = datetime.fromisoformat(
                subscription["expires_at"].replace(
                    "Z",
                    "+00:00"
                )
            )

            if expires.tzinfo is None:
                expires = expires.replace(
                    tzinfo=timezone.utc
                )

            now = datetime.now(timezone.utc)

            remaining = expires - now

            if remaining.total_seconds() <= 0:

                text = (
                    "⏰ انتهت مدة اشتراكك.\n\n"
                    "يمكنك تجديد الاشتراك من الباقات."
                )

            else:

                days = remaining.days
                hours = remaining.seconds // 3600

                text = (
                    "📊 اشتراكك النشط\n\n"
                    f"📅 تاريخ الانتهاء:\n"
                    f"{expires.strftime('%Y-%m-%d %H:%M')} UTC\n\n"
                    f"⏳ الوقت المتبقي:\n"
                    f"{days} يوم و {hours} ساعة"
                )

        await safe_edit(
            callback,
            text,
            main_keyboard()
        )

    except Exception:

        logger.exception(
            "Subscription status failed"
        )

        await safe_edit(
            callback,
            "تعذر تحميل معلومات اشتراكك.",
            back_keyboard()
        )


# =========================================
# RENEW SUBSCRIPTION
# =========================================

@dp.callback_query(F.data == "renew")
async def renew_handler(
    callback: CallbackQuery
):

    await callback.answer()

    await safe_edit(
        callback,
        "🔄 تجديد الاشتراك\n\n"
        "اختر الباقة التي تريد التجديد بها:",
        InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="💎 عرض الباقات",
                        callback_data="plans"
                    )
                ],
                [
                    InlineKeyboardButton(
                        text="🔙 رجوع",
                        callback_data="home"
                    )
                ]
            ]
        )
    )


# =========================================
# SUPPORT
# =========================================

@dp.callback_query(F.data == "support")
async def support_handler(
    callback: CallbackQuery
):

    await callback.answer()

    await safe_edit(
        callback,
        "📞 الدعم الفني\n\n"
        "للمساعدة في الاشتراك أو الدفع، "
        "يرجى التواصل مع إدارة البوت.",
        back_keyboard()
    )


# =========================================
# ADMIN PANEL
# =========================================

@dp.message(Command("admin"))
async def admin_handler(message: Message):

    if message.from_user.id != ADMIN_ID:

        await message.answer(
            "⛔ ليس لديك صلاحية الوصول."
        )

        return

    await message.answer(
        "⚙️ لوحة تحكم SUBTRACK\n\n"
        "مرحباً بك في لوحة الإدارة.",
        reply_markup=admin_keyboard()
    )


# =========================================
# ADMIN CALLBACKS
# =========================================

@dp.callback_query(F.data.startswith("admin_"))
async def admin_actions(
    callback: CallbackQuery
):

    if callback.from_user.id != ADMIN_ID:

        await callback.answer(
            "⛔ ليس لديك صلاحية.",
            show_alert=True
        )

        return

    sections = {

        "admin_plans":
            "📦 إدارة الباقات",

        "admin_users":
            "👥 إدارة المشتركين",

        "admin_payments":
            "💳 إدارة المدفوعات",

        "admin_stats":
            "📈 الإحصائيات"

    }

    title = sections.get(
        callback.data
    )

    if not title:

        await callback.answer(
            "القسم غير موجود.",
            show_alert=True
        )

        return

    await callback.answer()

    await callback.message.answer(
        f"{title}\n\n"
        "سيتم تفعيل وظائف هذا القسم "
        "في المرحلة القادمة."
    )


# =========================================
# HOME
# =========================================

@dp.callback_query(F.data == "home")
async def home_handler(
    callback: CallbackQuery
):

    await callback.answer()

    await safe_edit(
        callback,
        "🏠 القائمة الرئيسية\n\n"
        "اختر الخدمة المطلوبة:",
        main_keyboard()
    )


# =========================================
# HELP
# =========================================

@dp.message(Command("help"))
async def help_handler(message: Message):

    await message.answer(
        "SUBTRACK BOT - المساعدة\n\n"
        "/start - القائمة الرئيسية\n"
        "/admin - لوحة الإدارة\n"
        "/help - المساعدة"
    )


# =========================================
# GLOBAL ERROR HANDLER
# =========================================

@dp.errors()
async def error_handler(event):

    logger.error(
        "Unhandled update error: %s",
        event.exception,
        exc_info=(
            type(event.exception),
            event.exception,
            event.exception.__traceback__
        )
    )

    return True


# =========================================
# APPLICATION START
# =========================================

async def main():

    validate_config()

    logger.info(
        "SUBTRACK BOT is starting..."
    )

    try:

        await bot.delete_webhook(
            drop_pending_updates=False
        )

        await dp.start_polling(
            bot,
            allowed_updates=dp.resolve_used_update_types()
        )

    finally:

        await bot.session.close()


# =========================================
# ENTRY POINT
# =========================================

if __name__ == "__main__":

    try:

        asyncio.run(main())

    except KeyboardInterrupt:

        logger.info(
            "SUBTRACK BOT stopped manually."
        )

    except Exception:

        logger.exception(
            "SUBTRACK BOT stopped due to fatal error."
        )
