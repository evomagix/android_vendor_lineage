# Inherit common Lineage stuff
$(call inherit-product, vendor/lineage/config/common_mobile.mk)

PRODUCT_SIZE := full

# Include GoogleSansFlex font
$(call inherit-product-if-exists, external/google-fonts/google-sans-flex/fonts.mk)

# Apps (Camelot->CustomFiles, Etar->CustomCalendar, Recorder->CustomRecorder)
PRODUCT_PACKAGES += \
    Profiles \
    Seedvault

ifneq ($(PRODUCT_NO_CAMERA),true)
PRODUCT_PACKAGES += \
    Aperture
endif

ifneq ($(TARGET_EXCLUDES_AUDIOFX),true)
PRODUCT_PACKAGES += \
    AudioFX
endif

# Extra cmdline tools
PRODUCT_PACKAGES += \
    unrar \
    zstd

# Fonts
include packages/overlays/Lineage/fonts/fonts.mk

# Lineage LatinIME dictionaries retired (LatinIME replaced by CustomIME)
