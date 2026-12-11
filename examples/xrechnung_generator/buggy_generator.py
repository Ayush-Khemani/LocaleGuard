"""Deliberately defective mapping exercise for a trusted public CII template."""
import xml.etree.ElementTree as ET

CII = "{urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100}"
RAM = "{urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100}"


def render(template: bytes, buyer_reference: str, purchase_order: str) -> bytes:
    # The pinned CII Schematron includes a prefix-sensitive exception.
    ET.register_namespace("rsm", CII[1:-1])
    ET.register_namespace("ram", RAM[1:-1])
    ET.register_namespace("udt", "urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100")
    root = ET.fromstring(template)
    agreement = root.find(f"{CII}SupplyChainTradeTransaction/{RAM}ApplicableHeaderTradeAgreement")
    if agreement is None:
        raise ValueError("The template has no trade agreement")
    reference = agreement.find(RAM + "BuyerReference")
    if reference is None:
        raise ValueError("The template has no buyer reference element")
    if purchase_order:
        reference.text = buyer_reference
    else:
        agreement.remove(reference)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)
